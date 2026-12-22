# SENTRIX × CYVERA
**Shahzad Tufail Shaikh • 2K23/IT/148 • System and Network Administration • Dr Bilal Shaikh**

## What runs where

Windows browser → encrypted SSH tunnel → 127.0.0.1:8026 on EC2 → Uvicorn/FastAPI → local MySQL socket. HTTPS calls to model providers are optional. The existing Apache installation can also front this app on a separate loopback port as described below. No public web route is created. Use only on an authorized, trusted host. Any local user or process on the EC2 machine can reach this dashboard, so grant SSH access only to trusted administrators. Do not disclose or submit private keys.

The monitor automatically samples real VM CPU, memory and root disk usage every minute. CPU is a short point sample. A reading at or above 85% is flagged. The chart uses up to 60 samples. MySQL keeps the latest 1,440 samples and 200 runs. The history panel shows 20. These are shared host metrics, not measurements of each project. Sign-ins are fictional classroom scenarios. The sign-in correlation tool groups a single demo account over 50 seconds or less. Five failed events score High, fewer failures score Review and no failures score Low. No live authentication logs are collected.

The Planner selects HOST, AUTH or BOTH. Python runs the selected tools, the Analyst explains their output and the Reviewer suggests checks. These are three model roles plus two local tools. A missing or invalid plan defaults to BOTH. Offline mode runs the two tools without a model. A partial response is labelled. A simulated incident cannot establish compromise. The assistant never changes the host or blocks IP addresses.

## 1. Before installation

Use the same authorized administrator laptop as the previous projects. Confirm the public IP in the AWS EC2 console first. If it changed, replace it in every command. Keep the existing SSH rule restricted to your administrator IP. Do not open ports 8026, 8027 or 3306 in AWS. No new EC2 instance is needed. Cloud resources and API quotas may still cost money.

Save the ZIP in Downloads. In Windows PowerShell enter

    $key = "$env:USERPROFILE\.ssh\labops-ec2-2026"
    Test-Path $key
    scp -i $key "$env:USERPROFILE\Downloads\Sentrix-Cyvera.zip" ubuntu@3.106.203.236:~/
    ssh -i $key -o ExitOnForwardFailure=yes -L 127.0.0.1:8026:127.0.0.1:8026 ubuntu@3.106.203.236

Test-Path should return True. If it returns False, use the actual path to your authorized key. Do not type PowerShell commands at the Ubuntu prompt. If local port 8026 is occupied, change ONLY the first 8026 to 9026 and browse on 9026.

## 2. At the Ubuntu prompt

    cd ~
    unzip -n Sentrix-Cyvera.zip
    cd Sentrix
    free -h
    df -h /
    systemctl is-active apache2 mysql labops-ai ilmora
    sudo bash install.sh

The installer expects Ubuntu with an existing MySQL daemon and sudo mysql access, python3-venv, curl, openssl, ss and outbound pip access. It refuses occupied ports, existing names, less than 240 MiB available RAM or less than 750 MiB free disk. These are screening thresholds, not a resource guarantee. On a busy t3.micro stop here if resources are low. Do not stop the other projects to make room. If the installer fails after database creation, preserve its error message and inspect service status before retrying. It refuses to overwrite installations.

The installer creates /opt/sentrix148, a private venv, non-login user sentrix148, /etc/sentrix148.env (root only), schema and MySQL user sentrix148, and sentrix148.service. No global pip upgrades, Apache edits, database restarts or firewall changes. The service has one worker, 25% of one CPU quota and a 145 MiB memory ceiling. MySQL, installation processes and the OS still share resources with the other apps.

## 3. Configure AI

    sudo bash keys.sh

Enter a separate OpenRouter key at ROUTER_KEY, Groq key at GROQ_KEY, Cloudflare account ID at CF_ACCOUNT and Workers AI token at CF_KEY. Hidden input is normal. Enter skips each optional value. Use at least one working provider for the assignment. Each run of keys.sh replaces all provider settings. It preserves the generated database password. Never share the environment file, copy another project's keys without permission or show keys in screenshots.

Auto uses OpenRouter free routing, Groq and Cloudflare in order, skipping absent keys. Explicit selection uses that provider only. Check account quotas and pricing before using providers. Each full run normally uses three API calls. Auto retries can use more. The process caps attempts at 8 per minute and 36 per rolling day, resetting on restart. These limits are not billing controls. Only a fictional prompt and selected evidence should be sent. Use Offline for local testing.

## 4. Open and test

Keep SSH connected. Open http://127.0.0.1:8026/ on that same Windows laptop. A friend cannot use this URL remotely. After disconnecting, repeat only the SSH command to reopen the tunnel. The service continues collecting samples. Reload the page after updating keys.

1. Select Offline and Login burst. Click Run agents. Expect 5 failures, High, and a real host snapshot. This proves local operation only.
2. Select OpenRouter or another configured provider. Ask "Review both simulated authentication events and live host utilization. Explain the priority and two safe checks." Look for AI, provider/model entries and BOTH. Model choices may vary. Confirm the evidence. If the display says Rules only, the LLM did not finish.
3. Ask "Use HOST only. Which current resource is closest to the alert threshold?" Then use Routine and ask "Use AUTH only. How many sign-ins failed?" Compare the tool selection and evidence. Ask in Urdu or Roman Urdu if desired.
4. Open Host telemetry after two minutes. Export CSV. Select an earlier investigation under Run history. Click Print / PDF and select Save as PDF.
5. HTTP 401 indicates credentials should be checked. HTTP 429 means wait or check quota. Re-run keys.sh for the correct provider, never print secrets. Updated models or quotas may require adjustments to providers() in server.py.

## 5. Verification and screenshot checklist

Capture only non-sensitive output. Screenshots taken before actual deployment cannot prove a live test.

- Task 1. AWS EC2 running state, size and checks. Record Ubuntu version, RAM and storage. Document the existing shared VM accurately.
- Task 2. Capture security group rules with account details obscured and the following local listeners. Explain the SSH path and MySQL socket.
- Task 3. Capture the service and environment permissions. For an Apache demonstration, use the optional procedure below.
- Task 4. Capture the dashboard, two different online tool runs, provider names, evidence and export preview. Do not describe simulated sign-ins as actual incidents.
- Task 5. Capture the SQL summary below.
- Task 6. Capture the backup verification and service recovery. Retain the original screenshots for the technical report.

    hostnamectl
    free -h
    df -h /
    sudo ss -lnt | grep -E ':(8026|8027|3306) '
    systemctl is-active apache2 mysql labops-ai ilmora sentrix148
    sudo systemctl status sentrix148 --no-pager
    sudo stat -c '%a %U %G %n' /etc/sentrix148.env
    sudo mysql sentrix148 -e "SHOW TABLES; SELECT COUNT(*) AS samples FROM samples; SELECT id,JSON_UNQUOTE(JSON_EXTRACT(payload,'$.mode')) AS mode,JSON_UNQUOTE(JSON_EXTRACT(payload,'$.plan')) AS plan FROM runs ORDER BY id DESC LIMIT 6;"
    sudo bash recovery.sh
    systemctl is-active sentrix148

Recovery temporarily stops only Sentrix. It exports a root-only dump, restores to a new random schema, compares every row, drops only that test schema after matching and restarts Sentrix if previously active. A failed restore may leave a test schema for inspection. Retain a protected off-host backup. Never include dumps with submitted source.

## Optional Apache demonstration

The assignment requests Apache or Nginx. Apache already runs on this VM. For a Sentrix-specific reverse proxy, this OPTIONAL step adds a dedicated loopback virtual host and performs a graceful reload of shared Apache. It is excluded from the default install because even a reload may affect existing websites. Use only with administrator approval during a quiet window. Check both prior websites before and after. The helper requires proxy_http already enabled and a free port 8027.

    cd ~/Sentrix
    sudo bash apache-optional.sh
    sudo apache2ctl configtest

In another Windows PowerShell window, run

    ssh -i "$env:USERPROFILE\.ssh\labops-ec2-2026" -N -L 127.0.0.1:8027:127.0.0.1:8027 ubuntu@3.106.203.236

Open http://127.0.0.1:8027/ on Windows. If the proxy is not needed, undo only this optional step with sudo bash apache-optional.sh undo from ~/Sentrix on Ubuntu. This also reloads Apache.

## Stop and troubleshoot

    sudo journalctl -u sentrix148 -n 25 --no-pager
    sudo systemctl disable --now sentrix148

This stops the application and background sampling while preserving its database and files. If the optional proxy was installed, undo it first. To resume run sudo systemctl enable --now sentrix148. Verify both previous sites from their normal authorized devices. Never post a full log without checking it for sensitive data.

## Local testing for developers

In a separate Linux environment install requirements.txt and httpx. Run python verify.py for SQLite and mocked-model tests. For a local-only developer test from this folder use LOCAL_TEST=1 python -m uvicorn server:api --host 127.0.0.1 --port 8026. This uses test.db instead of MySQL. Do not submit that database. The actual assignment deployment uses MySQL.
