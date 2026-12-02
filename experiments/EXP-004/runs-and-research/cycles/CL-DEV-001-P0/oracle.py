"""SQL semantic oracle over the frozen primitive facts, not over learner code."""
import sqlite3


def verdict(facts,goals,outputs):
    db=sqlite3.connect(":memory:")
    db.execute("CREATE TABLE edge(k INT, u INT, v INT)")
    db.executemany("INSERT INTO edge VALUES (?,?,?)",facts)
    value=lambda x,y: bool(db.execute("""
        SELECT EXISTS (SELECT 1 FROM edge a JOIN edge b ON a.v=b.u
          WHERE a.k=0 AND b.k=1 AND a.u=? AND b.v=?)""",(x,y)).fetchone()[0])
    truth=[value(*p) for p in goals]
    if outputs is None:
        return truth,["refuse"]*len(truth)
    return truth,["exact" if a is b else "wrong" for a,b in zip(outputs,truth,strict=True)]
