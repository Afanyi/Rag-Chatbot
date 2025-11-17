import subprocess

def run_bandit():
    print("🔍 Running Bandit Security Analysis...\n")
    subprocess.run(["bandit", "-r", ".", "-f", "json", "-o", "bandit_report.json"])

if __name__ == "__main__":
    run_bandit()
