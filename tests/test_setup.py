"""The commands a whole device is set up with (no firmware needed)."""
from types import SimpleNamespace

from marsemu.plant.venus3_cli import configure_self_consumption


def _device(answers_from: float):
    """A stand-in that answers commands from ``answers_from`` seconds on."""
    handlers, sent, jobs = {}, [], []

    def inject(topic, cmd):
        sent.append((sim.now, cmd))
        if sim.now >= answers_from:
            for fn in handlers.get("mqtt_publish", []):
                fn("dev", cmd.encode())
    sim = SimpleNamespace(now=0.0, tickers=[], after=lambda dt, fn: jobs.append((sim.now + dt, fn)))
    control = SimpleNamespace(on=lambda k, fn: handlers.setdefault(k, []).append(fn), mqtt_inject=inject, image=b"")
    configure_self_consumption(SimpleNamespace(control=control, sim=sim))
    for fn in handlers["mqtt_subscribe"]:
        fn("ctrl")
    while jobs and sim.now < 60:
        job = min(jobs, key=lambda j: j[0])
        jobs.remove(job)
        sim.now = job[0]
        job[1]()
    return [c for _, c in sent if c.startswith("cd=2,")]


def test_mode_is_sent_again_until_the_device_answers():
    """Venus control 147 and 148 lose the command that follows their
    subscription, and stayed in manual mode."""
    assert _device(0.0) == ["cd=2,md=0"]
    assert _device(5.0) == ["cd=2,md=0"] * 2
    assert _device(1e9) == ["cd=2,md=0"] * 4
