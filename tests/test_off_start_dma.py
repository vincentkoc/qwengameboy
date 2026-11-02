"""Exact token/one-tap-packet clocks across a prepared start and active DMA."""

import gc

import pytest
from test_dma_cycle_frame import cartridge
from test_off_start import checked
from test_sameboy_reference import sources  # noqa: F401

from qwengameboy import core as k
from qwengameboy.bootstate import restore_validated, save_validated
from qwengameboy.current_sample_weights import compact
from qwengameboy.idle_cache import same_state
from qwengameboy.off_start import capture, create, new_reference
from qwengameboy.sameboy_reference import SameBoyReference
from qwengameboy.sparse_weights import emit
from qwengameboy.trace_hash import cpu_trace, phase_trace


def test_actual_token_and_one_tap_packet_prepared_dma_with_pending_disk(sources, tmp_path):  # noqa: F811
    image, objects = cartridge()
    image = bytearray(image)
    image[0x147], image[0x149] = 0x13, 3
    image[0x14D] = -sum(image[0x134:0x14D]) - 25 & 255
    data = bytes(image)
    # All tile/source/HRAM bytes were stored by the independent guest. Stop
    # immediately before its LCD enable; do not seed a reference DMA result.
    boundary = data.index(b"\x3e\x93\xe0\x40\xc3\x80\xff", 0x150) + 2
    canonical = None
    for packet in (False, True):
        probe = SameBoyReference(data, sources)
        try:
            for count in range(1000):
                probe.step()
                if probe.cpu_state()["pc"] == boundary:
                    break
            else:
                pytest.fail("original DMA guest did not reach prepared boundary")
            source = capture(probe, data, {"original_dma_instructions": count + 1})
            source_clock = probe.stats()["clock_8mhz"]
            compiled = k.compile_core(
                k.dmg_pages(),
                len(data),
                "mbc3",
                True,
                bus_control=True,
                timed_reads=True,
                timed_fetches=True,
                timed_writes=True,
                dmg_io=True,
                bus_start=True,
                split_bus=True,
                feedback=packet,
                phase_feedback=packet,
            )
            weights = emit(compiled)
            if packet:
                weights = compact(weights)
            machine = create(compiled, weights, data, source)
            reference = new_reference(machine, data, source)
            pending = tmp_path / f"dma-{packet}.safetensors"
            saved_at = None
            for n in range(400):
                fields = checked(machine, reference)
                probe.step()
                state = probe.cpu_state()
                actual = {
                    name: fields[hi] * 256 + fields[lo]
                    for name, hi, lo in (
                        ("af", k.A, k.F),
                        ("bc", k.B, k.C),
                        ("de", k.D, k.E),
                        ("hl", k.H, k.L),
                        ("sp", k.SPHI, k.SPLO),
                        ("pc", k.PCHI, k.PCLO),
                    )
                }
                actual.update(
                    divider=machine.host.divider,
                    ime=int(bool(fields[k.STATUS] & 1)),
                    halted=int(bool(fields[k.STATUS] & 4)),
                )
                assert actual == {name: state[name] for name in actual}, (packet, n)
                assert probe.stats()["clock_8mhz"] - source_clock == machine.host.cycle * 2
                if saved_at is None and machine.host.dma_pending_source is not None:
                    save_validated(machine, reference, data, pending)
                    saved_at = n + 1
            assert saved_at is not None and machine.host.dma_index == 160
            assert machine.host.mirror[0xFE00:0xFEA0] == probe.dma_state()["oam"] == objects
            assert machine.host.mirror[0xC100:0xC103] == b"\x10\x10\x2a"
            signature = (
                cpu_trace(machine.commits),
                phase_trace(machine.phase_tokens),
                machine.input_trace,
                machine.host.snapshot(),
            )
            if canonical is None:
                canonical = signature
            else:
                assert signature == canonical
            peer = create(compiled, weights, data, source)
            peer_reference = restore_validated(peer, data, pending)
            for _ in range(400 - saved_at):
                checked(peer, peer_reference)
            assert same_state(machine.backend.snapshot(), peer.backend)
            assert machine.host.snapshot() == peer.host.snapshot()
            assert machine.commits == peer.commits and machine.phase_tokens == peer.phase_tokens
            print(
                {
                    "packet_one_tap": packet,
                    "checked_records": 400,
                    "t_cycles": machine.host.cycle,
                    "saved_pending_at": saved_at,
                }
            )
            del peer, peer_reference, machine, reference, weights, compiled
            gc.collect()
        finally:
            probe.close()
