# README imagery

These images support the project introduction. They are not new execution results.

- `qwengameboy-cover.png`: adapted from Vincent's existing QwenGameBoy article
  cover. The illustration is AI-generated concept art, not a hardware photograph.
  Its display uses the final frame of the checked battle replay described below,
  tinted and fitted to the illustrated screen. The surrounding console, Qwen
  mark and coloured pixel field are retained. The composite is illustration,
  not a hardware photograph or an unmodified execution screenshot.
- `battle-gameplay.gif`: Pokémon Red's first rival battle, using the 270-frame,
  13.5-second presentation timeline from the article's checked battle animation.
  The 160 × 144 pictures are enlarged four times with nearest-neighbour sampling.
  The compiled run retained frame hashes, not all frame images; these pictures
  come from an independent SameBoy replay and each matches the corresponding
  compiled-run SHA-256. All 1,272 hashes were rechecked before this export.
  The replay follows one scripted turn from an emulator-prepared start: 28
  fixed actions and 13,520,814 checked records. Qwen was not the controller.
  Timing is retimed, not real-time; the host handles graphics and peripherals.
  See [the completed strict battle result](../../STATUS.md#strict-battle-continuation-completes-its-script).
- `battle-frame.png`: the final frame from that same replay, enlarged four times.
  Its raw 160 × 144 shade-byte SHA-256 is
  `c149ab6afc90428dec76563993a1dd12731debdad910afee07ceffbe11b08374`.
  This is a gameplay screenshot, not an extracted sprite or a game ROM.
- `qwen-and-cpu.gif`: looping animated version of the same recorded guided
  RIGHT replay. Playback is retimed, not real-time. Layer highlights are
  illustrative. The source animation is unchanged from the article draft.
- `homebrew-proof.png`: presentation of the full original homebrew frame and
  a nearest-neighbour crop of its 8 × 8 sprite, with explanatory labels. The
  underlying frame pixels are unchanged.
- `qwen-and-cpu.png`: existing still from the article's guided RIGHT replay.
  It combines recorded output with an explanatory register/memory grid.
  The grid is not measured activation telemetry or live inference.
  The example's 2,991 instructions are distinct from other homebrew proof runs.
- `homebrew-frame.png`: existing nearest-neighbour enlargement of the recorded
  160×144 original homebrew output. The small striped sprite is intentional.
  See [the demo](../DEMO.md) and [combined-model proof](../MERGED_MODEL.md) for
  the independent CPU and full-frame checks. No game ROM or commercial sprite
  is contained in this image.

Do not use these images to imply real-time play, autonomous Pokémon play, or a
completed trade. The companion article is not yet published.
