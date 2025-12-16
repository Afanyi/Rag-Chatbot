import subprocess

SCRIPTS = [
    "dependency_check.py",
    "run_bandit.py",
    "endpoint_smoketests.py",
]


def run_all():
    print(" Starting complete Security-Audit...\n")
    for script in SCRIPTS:
        print(f"\n  Running {script} ...\n")
        subprocess.run(["python", script])
    print("\nSecurity-Audit completed.")


if __name__ == "__main__":
    run_all()
