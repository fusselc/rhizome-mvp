"""Development worker. The public adapter has no diagnostic or stream channel."""

import resource
import sys
from time import perf_counter_ns, process_time_ns

from genesis.contract.codec import dumps, loads
from genesis.contract.packet import validate_packet

from .engine import Session


def peak_kib():
    # On Linux getrusage can include the parent's high water mark before exec.
    try:
        with open("/proc/self/status", encoding="ascii") as status:
            for line in status:
                if line.startswith("VmHWM:"):
                    return int(line.split()[1])
    except FileNotFoundError:
        pass
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


def single(policy):
    packet = loads(sys.stdin.buffer.read())
    setup_ns = predictions = preprocess_ns = 0
    start = process_time_ns()
    if policy in ("table_conflict", "symbolic"):
        from genesis.investigators import symbolic, table_conflict
        original = symbolic if policy == "symbolic" else table_conflict
        answer = original.solve(validate_packet(packet))
    else:
        session = Session(packet, policy, public=True)
        report = session.run()
        answer = report.answer
        setup_ns, predictions = session.setup_ns, session.predictions
        preprocess_ns = report.preprocess_ns
    elapsed = process_time_ns() - start
    sys.stdout.buffer.write(dumps(answer))
    sys.stdout.buffer.flush()
    sys.stderr.buffer.write(dumps(dict(
        cpu_ns=process_time_ns(), solve_ns=elapsed, rss_kib=peak_kib(),
        setup_ns=setup_ns, preprocess_ns=preprocess_ns, predictions=predictions,
    )))


def evolving(policy):
    """Read one snapshot per line. Do not inspect a future edit to allocate work."""
    packet = validate_packet(loads(sys.stdin.buffer.readline()))
    session = None
    for line in sys.stdin.buffer:
        snapshot = loads(line)
        wall, start = perf_counter_ns(), process_time_ns()
        setup_ns = 0
        if session is None:
            session = Session(packet, policy, scenario=packet["task"]["max_faults_per_law"])
            setup_ns = session.setup_ns
        report = session.run(snapshot["records"], snapshot["limits"])
        payload = {"answer": report.answer, "withdrawn": sorted(report.withdrawn),
                   "restored": sum(bits.bit_count() for bits in report.restored.values())}
        timing = dict(cpu_ns=process_time_ns() - start, wall_ns=perf_counter_ns() - wall,
                      rss_kib=peak_kib(), setup_ns=setup_ns, preprocess_ns=report.preprocess_ns)
        sys.stdout.buffer.write(dumps(dict(payload, timing=timing)))
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    if sys.argv[1] == "--evolving":
        evolving(sys.argv[2])
    else:
        single(sys.argv[1])
