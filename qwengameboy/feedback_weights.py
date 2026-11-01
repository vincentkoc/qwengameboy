"""Experimental numeric projections from the final, pre-norm residual.

These are emitted coefficients, not callbacks that reconstruct CPU results.
The input projection produces the entire next embedding, including ballast.
"""

from .vendor.graph import ONE


def keep(compiled):
    expressions = compiled.code[:]
    if compiled.feedback:
        expressions += list(compiled.feedback["inputs"].values()) + compiled.feedback["trace"]
    return {d for e in expressions for d in e.terms if d != ONE}


def emit(compiled, layout, zeros):
    if not compiled.feedback:
        return {}

    def row(matrix, index, expression):
        for dim, coefficient in expression.terms.items():
            column = layout.off if dim == ONE else layout.dim(dim)
            gain = coefficient / layout.ballast if dim == ONE else coefficient
            matrix[index, column] += float(gain)

    inputs = zeros(layout.hidden, layout.hidden)
    for i in range(layout.off, layout.off + layout.m):
        inputs[i, i] = 1
    for dim, expression in compiled.feedback["inputs"].items():
        row(inputs, layout.dim(dim), expression)
    trace = zeros(len(compiled.feedback["trace"]), layout.hidden)
    for index, expression in enumerate(compiled.feedback["trace"]):
        row(trace, index, expression)
    return {"feedback_input": inputs, "feedback_trace": trace}
