"""Kernel C: the whole problem handed to an off-the-shelf database engine.

One in-memory SQLite database per arity and family set holds the rules and, for each input
that occurs, the rules indexed by the value they predict. Triggers keep, for every law, the
number of records each rule agrees with, so an admissible rule is a row of an indexed
aggregate view. Agreements are stored and not misses, because a record agrees with few rules.
"""

import sqlite3
from functools import lru_cache
from itertools import count

from genesis.contract.families import FAMILIES, domain_points, enumerate_family, families_for, predict

SCHEMA = """
PRAGMA journal_mode = OFF;
PRAGMA synchronous = OFF;
CREATE TABLE rule (id INTEGER PRIMARY KEY, family TEXT, params TEXT);
CREATE TABLE pred (point INTEGER, value INTEGER, rule INTEGER,
                   PRIMARY KEY (point, value, rule)) WITHOUT ROWID;
CREATE TABLE evidence (law INTEGER, id TEXT, point INTEGER, low INTEGER, high INTEGER,
                       PRIMARY KEY (law, id)) WITHOUT ROWID;
CREATE TABLE support (law INTEGER, rule INTEGER, agree INTEGER,
                      PRIMARY KEY (law, rule)) WITHOUT ROWID;
CREATE INDEX strongest ON support (law, agree);
CREATE TRIGGER added AFTER INSERT ON evidence BEGIN
    INSERT INTO support
        SELECT new.law, rule, 1 FROM pred
        WHERE point = new.point AND value BETWEEN new.low AND new.high
        ON CONFLICT (law, rule) DO UPDATE SET agree = agree + 1;
END;
CREATE TRIGGER withdrawn AFTER DELETE ON evidence BEGIN
    UPDATE support SET agree = agree - 1 WHERE law = old.law AND rule IN
        (SELECT rule FROM pred WHERE point = old.point AND value BETWEEN old.low AND old.high);
    DELETE FROM support WHERE law = old.law AND agree = 0;
END;
"""

LABELS = """
SELECT e.id, SUM(p.rule IS NULL), COUNT(*)
FROM evidence e CROSS JOIN admissible a
LEFT JOIN pred p ON p.point = e.point AND p.rule = a.rule AND p.value BETWEEN e.low AND e.high
WHERE e.law = ? GROUP BY e.id
"""


class Database:
    def __init__(self, arity, families):
        self.arity = arity
        self.link = sqlite3.connect(":memory:", isolation_level=None)
        self.link.executescript(SCHEMA)
        self.link.execute("CREATE TEMP TABLE admissible (rule INTEGER PRIMARY KEY)")
        self.rules = [(f, p) for f in families_for(arity, families) for p in enumerate_family(f)]
        self.link.executemany("INSERT INTO rule VALUES (?, ?, ?)",
                              ((i, f, repr(p)) for i, (f, p) in enumerate(self.rules)))
        self.points = {}
        self.laws = count()

    def point(self, inputs):
        """The input's number. Its predictions are stored the first time it occurs."""
        key = tuple(inputs)
        if key not in self.points:
            number = self.points[key] = len(self.points)
            self.link.execute("BEGIN")
            self.link.executemany(
                "INSERT INTO pred VALUES (?, ?, ?)",
                sorted((number, predict(*rule, key), i) for i, rule in enumerate(self.rules)),
            )
            self.link.execute("COMMIT")
        return self.points[key]


@lru_cache(maxsize=None)
def _database(arity, families):
    return Database(arity, families)


class Sql:
    def __init__(self, arity, families=None):
        self.db = _database(arity, tuple(sorted(FAMILIES if families is None else families)))
        self.law = next(self.db.laws)
        self.size = 0

    def add(self, record):
        point = self.db.point(record["inputs"])
        value, tolerance = record["value"], record["tolerance"]
        self.db.link.execute("INSERT INTO evidence VALUES (?, ?, ?, ?, ?)",
                             (self.law, record["id"], point, value - tolerance, value + tolerance))
        self.size += 1

    def retract(self, record):
        self.db.link.execute("DELETE FROM evidence WHERE law = ? AND id = ?", (self.law, record["id"]))
        self.size -= 1

    def _select(self, k):
        """Fill the admissible table and return how many rules it holds."""
        run = self.db.link.execute
        run("DELETE FROM admissible")
        if self.size <= k:
            return run("INSERT INTO admissible SELECT id FROM rule").rowcount
        return run("INSERT INTO admissible SELECT rule FROM support WHERE law = ? AND agree >= ?",
                   (self.law, self.size - k)).rowcount

    def report(self, k):
        if not self._select(k):
            return "empty", [], {}
        labels = {
            rid: "consistent" if not missed else "contradictory" if missed == total else "undetermined"
            for rid, missed, total in self.db.link.execute(LABELS, (self.law,))
        }
        chosen = [self.db.rules[i] for (i,) in self.db.link.execute("SELECT rule FROM admissible")]
        points = domain_points(self.db.arity)
        values = [predict(*chosen[0], p) for p in points]
        for rule in chosen[1:]:
            if any(predict(*rule, p) != v for p, v in zip(points, values)):
                return "underdetermined", [chosen[0], rule], labels
        return "determined", chosen[:1], labels

    def touch(self, record_ids, k):
        total = self._select(k)
        marks = ",".join("?" * len(record_ids))
        (hit,) = self.db.link.execute(
            f"""SELECT COUNT(DISTINCT a.rule) FROM evidence e CROSS JOIN admissible a
                LEFT JOIN pred p ON p.point = e.point AND p.rule = a.rule
                     AND p.value BETWEEN e.low AND e.high
                WHERE e.law = ? AND e.id IN ({marks}) AND p.rule IS NULL""",
            (self.law, *record_ids)).fetchone()
        return "all" if hit == total else "some" if hit else "none"
