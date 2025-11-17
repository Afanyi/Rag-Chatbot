import subprocess

def run_pip_audit():
    print("🔍 Running pip-audit...\n")
    subprocess.run(["pip-audit"])

if __name__ == "__main__":
    run_pip_audit()
