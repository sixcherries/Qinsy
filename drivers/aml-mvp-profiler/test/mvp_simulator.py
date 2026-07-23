#!/usr/bin/env python3
"""AML MVP fish telegram simulator for Qinsy driver bench testing.

Emits scan lines in the format decoded by the "Generic - AML MVP Profiler"
Qinsy driver:

    <depth> <sound_velocity> <salinity> <temperature><CR><LF>

The simulated fish runs continuous profile cycles: free-fall descent to the
target depth, then winch recovery to the surface. SV, salinity and
temperature follow a simple depth-dependent water column model with noise.

Examples:
    python3 mvp_simulator.py --udp 192.168.1.50:4001 --rate 10
    python3 mvp_simulator.py --serial /dev/ttyUSB0 --baud 9600
    python3 mvp_simulator.py --stdout
"""

import argparse
import math
import random
import socket
import sys
import time


def water_column(depth):
    """Return (sv m/s, salinity PSU, temperature degC) for a depth in metres."""
    # Warm mixed layer over a thermocline at ~30 m.
    temp = 12.0 - 6.0 * (1.0 / (1.0 + math.exp(-(depth - 30.0) / 8.0)))
    sal = 31.0 + 2.5 * (1.0 / (1.0 + math.exp(-(depth - 30.0) / 10.0)))
    # Medwin's simplified sound speed equation.
    sv = (1449.2 + 4.6 * temp - 0.055 * temp ** 2 + 0.00029 * temp ** 3
          + (1.34 - 0.010 * temp) * (sal - 35.0) + 0.016 * depth)
    return sv, sal, temp


def scan_lines(rate, max_depth, descent_speed, recovery_speed):
    """Yield telegram strings forever, one profile cycle after another."""
    depth = 0.0
    descending = True
    dt = 1.0 / rate
    while True:
        if descending:
            depth += descent_speed * dt
            if depth >= max_depth:
                depth = max_depth
                descending = False
        else:
            depth -= recovery_speed * dt
            if depth <= 0.0:
                depth = 0.0
                descending = True
        sv, sal, temp = water_column(depth)
        yield "%.3f %.3f %.3f %.3f\r\n" % (
            max(depth + random.gauss(0.0, 0.02), 0.0),
            sv + random.gauss(0.0, 0.05),
            sal + random.gauss(0.0, 0.005),
            temp + random.gauss(0.0, 0.01),
        )


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    out = ap.add_mutually_exclusive_group(required=True)
    out.add_argument("--udp", metavar="HOST:PORT",
                     help="send telegrams over UDP to HOST:PORT")
    out.add_argument("--serial", metavar="PORT",
                     help="send telegrams out a serial port (needs pyserial)")
    out.add_argument("--stdout", action="store_true",
                     help="print telegrams to stdout")
    ap.add_argument("--baud", type=int, default=9600,
                    help="serial baud rate (default 9600)")
    ap.add_argument("--rate", type=float, default=10.0,
                    help="scans per second (default 10)")
    ap.add_argument("--max-depth", type=float, default=150.0,
                    help="profile turnaround depth in metres (default 150)")
    ap.add_argument("--descent-speed", type=float, default=3.5,
                    help="free-fall speed m/s (default 3.5)")
    ap.add_argument("--recovery-speed", type=float, default=2.0,
                    help="winch recovery speed m/s (default 2.0)")
    args = ap.parse_args()

    if args.udp:
        host, _, port = args.udp.rpartition(":")
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        dest = (host, int(port))
        send = lambda line: sock.sendto(line.encode("ascii"), dest)
    elif args.serial:
        try:
            import serial
        except ImportError:
            sys.exit("pyserial is required for --serial: pip install pyserial")
        port = serial.Serial(args.serial, args.baud, timeout=0)
        send = lambda line: port.write(line.encode("ascii"))
    else:
        send = lambda line: sys.stdout.write(line) or sys.stdout.flush()

    period = 1.0 / args.rate
    try:
        for line in scan_lines(args.rate, args.max_depth,
                               args.descent_speed, args.recovery_speed):
            send(line)
            time.sleep(period)
    except (KeyboardInterrupt, BrokenPipeError):
        pass


if __name__ == "__main__":
    main()
