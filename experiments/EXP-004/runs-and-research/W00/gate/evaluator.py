"""External hidden-form interpreter, deliberately not importing learner."""
def truth(form):
    table = list(range(7))
    for op, n in form:
        if op == "add":
            table = [(v+n)%7 for v in table]
        elif op == "mul":
            table = [(v*n)%7 for v in table]
        else:
            raise ValueError(op)
    return table

def accepts(table, program):
    if not isinstance(program, list) or len(program) != 2:
        return False
    a, b = program
    if any(type(v) is not int or not 0 <= v < 7 for v in (a,b)):
        return False
    # Independent evaluator represents affine map as a recurring residue.
    residue = b
    for expected in table:
        if residue != expected:
            return False
        residue = (residue+a)%7
    return True
