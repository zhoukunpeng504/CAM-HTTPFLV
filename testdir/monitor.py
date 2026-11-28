# coding:utf-8
# write by zkp

import psutil
import time
import argparse
from datetime import datetime


def get_process_stats(pids):
    """获取指定PID及所有子进程的CPU累计时间和RSS内存"""
    stats = {}

    for pid in pids:
        try:
            parent = psutil.Process(pid)
            processes = [parent] + parent.children(recursive=True)

            for proc in processes:
                try:
                    with proc.oneshot():
                        key = (proc.pid, proc.create_time())
                        cpu = proc.cpu_times()
                        memory = proc.memory_info().rss

                    # 使用PID+创建时间去重，避免重复统计
                    stats[key] = (cpu.user + cpu.system, memory)

                except (psutil.NoSuchProcess,
                        psutil.AccessDenied,
                        psutil.ZombieProcess):
                    continue

        except (psutil.NoSuchProcess,
                psutil.AccessDenied,
                psutil.ZombieProcess):
            continue

    return stats


def monitor(pids, interval=0.5):
    previous = get_process_stats(pids)
    last_time = time.monotonic()

    try:
        while True:
            time.sleep(interval)

            current = get_process_stats(pids)
            now = time.monotonic()
            elapsed = now - last_time

            cpu_seconds = 0.0

            for key, (cpu_time, _) in current.items():
                if key in previous:
                    cpu_seconds += max(
                        0, cpu_time - previous[key][0]
                    )

            cpu_cores = cpu_seconds / elapsed
            memory_mb = sum(
                memory for _, memory in current.values()
            ) / (1024 * 1024)

            timestamp = datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S.%f"
            )[:-3]

            print(
                f"{timestamp} "
                f"进程数:{len(current)} "
                f"CPU占用:{cpu_cores:.3f}核 "
                f"内存占用:{memory_mb:.2f}MB",
                flush=True
            )

            previous = current
            last_time = now

    except KeyboardInterrupt:
        print("\n监控结束")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "pids",
        type=int,
        nargs="+",
        help="一个或多个进程PID"
    )
    parser.add_argument(
        "-i", "--interval",
        type=float,
        default=0.5,
        help="采样间隔，默认0.5秒"
    )

    args = parser.parse_args()

    if args.interval <= 0:
        parser.error("采样间隔必须大于0")

    monitor(args.pids, args.interval)
