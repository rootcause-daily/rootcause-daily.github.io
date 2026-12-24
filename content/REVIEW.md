# Technical details flagged for human review

Writers flag details they weren't certain of. Check these before using the tickets for teaching.

## A+ (aplus-a)
- `netsh wlan show interfaces` layout for "Radio status: Hardware Off / Software On" (written from memory).
- Field-report causes: dust bubble under a screen protector causing phantom touches; USB 3.0 noise near a 2.4 GHz Wi-Fi dongle.
- 79 mm fuser vs 94 mm drum repeat distances are from a *fictional* model's service manual.
- From memory: "50.2 Fuser Error" (HP 50.x = fuser); update error 0x800F081F; stop code 0x7A with 0xC000009C;
  Explorer crash with faulting module windows.storage.dll; "MMC could not create the snap-in" fixed by sfc
  (can also be registry-related, which sfc doesn't fix).
- Evidence filed under the nearest action: router admin page under "visual"; sfc/DISM under "safemode"; printer jam log under "eventvwr".

## A+ (aplus-d)
- Beep codes: AMI 5 short = processor; Award 1 long + 2 short = video (case says "board manual").
- ASUS-style POST "CPU Fan Error! Press F1 to Run SETUP".
- WHEA-Logger 18 "Processor Core / Cache Hierarchy Error"; Prime95 "FATAL ERROR: Rounding was 0.5, expected less than 0.4";
  Kernel-Processor-Power Event 37 wording.
- Boot codes: 0xc000014c (corrupt BCD); 0xc000000e after cloning with bcdedit device/osdevice "unknown";
  bcdedit "The boot configuration data store could not be opened..."; one case vague about the screen after bcdedit /delete.
- Tablet PC Settings "Reset" only available with custom calibration data; stale calibration after digitizer replacement.
- Kiosk rotated to portrait needing vendor touch recalibration (Windows may handle some screens itself).
- DisplayPort pin 20 (DP_PWR) cable preventing wake; HDMI "High Speed" 10.2 Gbps vs ~18 Gbps for 4K60.
- Encoder strip cleaning advice (lint-free cloth lightly dampened with water) and symptom set.
- Local-proxy adware (127.0.0.1 proxy + rogue root cert); Android "Special app access > Display over other apps / Device admin apps".

## Helpdesk (helpdesk-d)
- RDP with NLA: expired password shown as "The Local Security Authority cannot be contacted" (widely reported, unverified).
- Litigation hold case: Recoverable Items folder full (100 GB) while main mailbox is 12.6 GB → answer mailbox_full.
- Exact wording unverified: NPS Event 6273 reason for a disabled computer account; Server Manager "...requires a restart";
  NETLOGON 3210; Kerberos 4768 result 0x12 for a disabled computer account.
- Paraphrased: Power BI "Upgrade to Power BI Pro" prompt; Outlook "Mailbox full" bar; OTP server, copier and NAS log lines.
- Probably fine: msiexec 3010; camera error 0xA00F4244; Kubernetes CronJob UTC without spec.timeZone; Exchange Online
  98/99/100 GB quota tiers; LDAP 49 sub-code 532; Kerberos 0x17/0x18/0x12/0x25.
- Nit: hd-0143 (Realtek audio driver) uses a US date format while other tickets use DD/MM.
- Domain-typo case uses fabrikam.example vs fabirkam.example; ".example" never resolves in reality.

## Helpdesk (helpdesk-c)
- Windows `ping 0.0.0.0` → "PING: transmit failed. General failure." (believed correct).
- Client Kerberos: System log Security-Kerberos Event 3, "Error Code: 0x25 KRB_AP_ERR_SKEW".
- NPS Event 6273 reason code 48 ("did not match any configured network policy").
- Exchange Online message trace rows and the 2-day moderation expiry are realistic paraphrases, not exact output.
- Office licensing: "Disabled 30 days after expiry" lifecycle; ended Visio trial → view-only (unverified);
  work install activated with a personal M365 Family account (believed possible).
- RD Gateway, Outlook certificate alert and Access "placed in a state" messages quoted from memory.
- Clock-skew web server case assumes Kerberos-only (NTLM disabled), stated in the case.
- HP 49.4C02 is real; other printer firmware notes and vendor console text are invented (unnamed vendors).
- Fibre optics: -4 dBm normal vs -14.9 dBm bad for 10GBASE-SR is approximate.
- Writer notes several words had to be kept out of tickets (e.g. "activation", "office", "raid"); adding look-alikes
  for those would allow more natural wording.

## Linux (linux-b) — pending merge (waits for other Linux batches; spread cap)
- Exact wording unverified: Elasticsearch "max number of threads [1024] ... at least [4096]"; Prometheus "lock DB directory
  ... permission denied"; Kafka LogDirFailureChannel lines; MariaDB "Errcode: 13"; Grafana "GF_PATHS_DATA ... is not
  writable"; Chrome "pthread_create: Resource temporarily unavailable (11)"; JVM "pthread_create failed (EAGAIN)";
  rsync "io.c(232)".
- util-linux/systemd strings: "su: failed to execute /bin/bash: Resource temporarily unavailable";
  "Unmounting timed out. Terminating."; ifupdown "Error: Nexthop has invalid gateway."
- Formats: `file` output for CRLF Python scripts; `quota -s` layout; smbd lsof line; WSL drvfs mount line.
- Behaviour claims: netplan dhcp4-overrides use-routes:false drops the DHCP default gateway; Debian `adduser --system`
  → /usr/sbin/nologin; InnoDB temp files as /tmp/ibXXXXXX (deleted); VMware cmd_age=180s vs Tools' 180 s disk timeout.
- NFS hang wchan shown as rpc_wait_bit_killable (killable on modern kernels, so no "can't kill" claim).
- CRLF hosts-list case: ssh's garbled ": Name or service not known" line is approximated.

## Networkle (founder, 45 tickets)
- Wireshark Info strings from memory: RST to closed port "Seq=1 Ack=1"; "Client Hello (SNI=…)" (newer Wireshark only);
  frame lengths (60-byte padded RSTs, 214-byte G.711 RTP); RADIUS "Duplicate Request" suffix; zero-window probe rows.
- Vendor log formats to verify: ASA 106023/106015/302014 ("Conn-timeout"); NPS 6273 reason 265; ISC dhcpd "wrong network"
  NAK; Linux "Possible SYN flooding… Sending cookies"; pfirewall.log lines; SMBServer/Audit 3000 (only with SMB1 auditing).
  Generic (not exact syntax): IPS threat log, cloud-proxy/MPLS details, "NAT pool exhausted".
- Arguable answers: dhcp_nak relies on a buggy client retrying after NAK; nat_hairpin shown as drop (some routers half-DNAT);
  mtu_blackhole vs mss_clamp and bufferbloat vs link_saturated overlap (no cross-accepts); arp_spoof includes TLS re-signing.
- Approximations: krb_spn assumes decrypted HTTPS (stated); ldap_bind shows cleartext simple bind on 389; Kerberos skew
  timestamps in the note; Windows SYN retry timings; `tcp-map … window-scale clear` syntax.

## Windows Server & AD (founder, 15 tickets)
- gpo_sec_filter: how gpresult shows a user GPO after MS16-072 removed computer Read (case relies on GPMC Delegation tab).
- subnet_missing: assumes `nltest /dsgetdc` omits "Our Site Name" when the client has no site.
- usn_rollback: event 2095 wording; claim that a storage LUN rollback doesn't change VM-GenerationID.
- lingering_objects backstory overlaps tombstone_exceeded (hint points to 8606/1988); reviewer may prefer accept.
- dup_spn: "Cannot generate SSPI context" symptom; KDC event 11 also mentions NTLM downgrade.
- From memory: KDC 11, SQL SPN registration error 0x2098, KCC 1311 (0xC000051F), DFSR 2213, NETLOGON 5807.

## SOC Analyst (founder, 15 tickets)
- Entra sign-in codes 50126 / 50074 / 500121 ("user declined"); detail strings paraphrased.
- Windows events 4769 enc 0x17 (Kerberoasting), 4624 type 10, 7045, comsvcs MiniDump; column layouts simplified.
- Approximate technique mappings in synonyms: BEC→T1656, legacy auth→T1078, personal email exfil→T1048.003, T1136.
- Pentest ticket's evidence is Kerberoasting; deciding clue is the change record (kerberoasting set as "near"). Confirm teaching choice.
- impossible_travel_real is named "Account takeover with stolen password"; overlaps somewhat with mfa_fatigue / phishing stories.

## Virtualization & Storage (founder, 15 tickets)
- APD/PDL vmkernel.log lines from memory; line numbers (StorageApdHandler:1066, nmp_ThrottleLogForDevice:3893) illustrative;
  140 s APD timeout and PDL sense 0x5 0x25 0x0 believed correct.
- Kerberos delegation: 0x8009030E and cifs / "Microsoft Virtual System Migration Service" targets; no VMMS event ID used.
- VSS: SQLWRITER 24583 and vssadmin format real; error 32768 for failed recovery checkpoint as in common backup logs;
  "odd collation" trigger is just a plausible story.
- esxtop: %RDY as VM group totals; memory/disk tables show a subset of real columns.
- EVC error text paraphrased; Skylake/Ice Lake used as generations; array "ACME" and naa. IDs fictional.

## Kubernetes (founder, 15 tickets)
- containerd pull errors reconstructed from memory ("not found", "…[manifests 3.2.1]: 401 Unauthorized", Docker Hub 429
  "toomanyrequests"); "manifest unknown" only in the dev's docker pull quote.
- FailedScheduling preemption suffixes ("No preemption victims found…", "Preemption is not helpful…").
- Kubelet cert case: bootstrap.go / "unable to load bootstrap kubeconfig" lines from memory.
- SIGTERM case uses node as PID 1 with no handler (rewritten from an sh -c wrapper).
- CoreDNS case is a forwarding loop (nodes' resolv.conf → 127.0.0.53) filed under coredns_down; maybe add a
  dedicated "forwarding loop" diagnosis.
- Wrong-arch case gives exit code 255 for "exec format error" (unsure; could be removed).
- get pods -o wide omits NOMINATED NODE / READINESS GATES columns for width.
- Synonyms added to avoid giveaways: "gpu", "replicas pending", "gpu pool", "replicas", "name resolution".

## Cloud: Azure & AWS (founder, 15 tickets)
- vcpu_quota: Azure `OperationNotAllowed` "exceeding approved ... Cores quota" (newer ARM may return QuotaExceeded).
- kv_rbac_vs_policy: Key Vault 403 with DecisionReason 'DeniedWithNoValidRBAC' / ForbiddenByRbac, layout from memory.
- kms_key_policy: CloudTrail Decrypt errorMessage wording is a best recollection (S3 itself returns generic AccessDenied).
- trust_policy: GitHub OIDC sub `repo:...:environment:production` (confident); CloudTrail principalId format less certain.
- api_throttling: Terraform AWS provider v5 "exceeded maximum number of attempts, 25 ... RequestLimitExceeded".
- probe_failing: Application Gateway probe log paraphrased; udr_wrong_hop NSG flow logs shown Allowed (simplified).
- Not yet exercised: EC2 InsufficientInstanceCapacity, Azure deny assignments (check exact strings when used).

## Linux (linux-d, turn 1: 40 tickets)
- Kernel panic: real formats ("unknown-block(0,0)", taint flags); stack addresses and `secagent` module invented.
- Ubuntu /boot full: compressor error omitted; "update-initramfs: failed for ... with 1." from memory.
- Cron: TZ= vs CRON_TZ= behaviour on cronie (documented); "restart cron after TZ change" lesson is general knowledge.
- logrotate "parent directory has insecure permissions" text; "unknown option ... -- ignoring line" + exit 1 for typo (assumed).
- Redis low-ulimit maxclients warning wording may vary by version.
- SELinux: AVC format real, values invented; fresh filesystem shows unlabeled_t until relabel (assumed);
  RHEL postgresql check script reports unreadable data dir as "missing or empty" (assumed).
- Apache AH00035 alongside SELinux denial in the /srv web-root ticket (assumed pairing).

## Linux (linux-a, turn 1: 38 tickets)
- sudo 1.8 parse-error format (">>> /etc/sudoers: syntax error near line N <<<", "unable to initialize policy plugin");
  cases placed on CentOS 7 / Ubuntu 20.04 (sudo 1.9 may print path:line:col).
- sudoers: lowercase Cmnd_Alias name treated as syntax error (aliases must be UPPERCASE).
- sshd: "Failed publickey for ..." assumed only at LogLevel VERBOSE.
- From memory: NVMe smartctl fields, Critical Warning 0x05, "I/O Cmd(0x2) ... (sct 0x2 / sc 0x81) DNR"; XFS
  "Metadata corruption detected at xfs_dir3_block_read_verify"; ext4 "ext4_check_descriptors: Checksum for group 0 failed";
  Ubuntu "The root filesystem on /dev/sda2 requires a manual fsck"; pam_google_authenticator "Invalid verification code";
  rsync "[sender] read errors mapping ...: Input/output error (5)".
- Pack has no SMART/iostat/docker action: smartctl shown under "Package & shell history", iostat under "df" (reads oddly).
  Consider adding a hardware/disk-health action in a future pack revision (defaults must not contradict existing cases).
- Masked systemd-resolved dns_resolver case: lxb_unit_masked is a "near", not accepted. Confirm.

## Linux (linux-c, turn 1: 35 tickets)
- Least sure: Prometheus log line format; RabbitMQ "ERROR: epmd error for host mq02: nxdomain (non-existing domain)";
  Ubuntu initramfs "Gave up waiting for root file system device… ALERT!"; iproute2 "Error: Nexthop has invalid gateway.";
  PostgreSQL 15 "..., SSL off" wording.
- Paraphrased: server console message in the mirror-disk case; systemd-networkd message in the /23 case.
- /boot-full apt output intentionally partial ("... No space left on device").
- Assumes sshd INFO logging shows "maximum authentication attempts exceeded".
- hosts-file cases set on Debian/Ubuntu (`hosts: files dns`; RHEL's myhostname would resolve own name anyway).

## Windows Server & AD (founder turn 2: 30 tickets)
- KDC event 14 wording and etype list from memory (enc_type_mismatch); DHCP event 1020 text from memory.
- dhcp_failover_state warnings described generally (no event ID).
- selective_auth: 4625 status 0xC0000413 placed in the file server's Security log (exact logging location may differ).
- smb_signing: 24H2 signing-required default correct; client error given generically as 0x80004005.
- cluster_quorum: relies on dead witness + node2 crash; with dynamic quorum survival depends on vote holder.
- wsus_retired_server: 0x80072EE7 correct; WindowsUpdate.log lines illustrative.
- ldap_signing: event 2887 text shortened. iis_pool_identity also accepts svc_acct_password.

## SOC Analyst (founder turn 2: 30 tickets)
- AD events (fairly confident): 4740 Caller Computer = Exchange (ActiveSync); 4625 type 4 0xC000006A + task 0x8007052E;
  DCSync 4662 GUIDs 1131f6aa / 1131f6ad; 4728/4729; 4768 Pre-Auth 0 + 0x17; LDAP DONT_REQ_PREAUTH filter; 5136 gPLink.
- Pass-the-hash: type 9 logon "seclogo" on source, NTLM type 3 on targets, no TGT; 4624 field names simplified.
- Built-in Administrator lockout described as host-specific (newer Windows can lock it).
- certutil -urlcache user-agent "CertUtil URL Agent" (unverified).
- Cases with an earlier cause in the evidence ask for the alerted activity (mailbox_rule_abuse after phishing,
  cryptominer after PHP plugin, dcsync after Kerberoasting, ransomware_precursor via PsExec) with "near" hints. Confirm.
- Product names invented (FleetOps, QuickHelp, VaultBackup, Guardline); rclone only as OriginalFilename.

## Virtualization & Storage (founder turn 2: 30 tickets)
- Confident: FailoverClustering 1135/1177/1564/1069; fairly sure: Hyper-V-High-Availability 21502. VMMS merge-failure text paraphrased.
- Backup log lines follow Veeam-style wording from memory ([nbd]/[hotadd], hot-add failover, "CBT data is invalid...");
  integration-services saved-state checkpoint line is generic.
- Assumes outdated ICs in a 2012 R2 guest force saved-state backups on a 2022 host (check).
- VMware Tools one-off time sync on vMotion stepping the clock forward 9 min (believed correct).
- Dedupe ticket uses a generic array dashboard; impact varies by array.
- vmware.log stun lines real format, timestamps approximate; AVHDX "create+delete checkpoint" is a field workaround.
- CSV ticket: IncompatibleFileSystemFilter real, filter name `epsfilter` invented; MACFLAP lines Cisco-format; IDs invented.

## Kubernetes (founder turn 2: 30 tickets)
- containerd upgrade error `invalid plugin key URI "cri" expect io.containerd.x.vx` (fairly sure).
- ingress-nginx log lines from memory; file:line prefixes (store.go:432, controller.go:1387) invented.
- HPA "missing request for cpu in container X of Pod Y" quoting may differ.
- Eviction messages follow kubelet format; numbers invented.
- "cri plugin not initialized" caused by calico-node DaemonSet nodeSelector (plausible but uncommon).
- ndots ticket timings simplified (1.4 s NXDOMAIN from a slow corporate search domain).

## Cloud: Azure & AWS (founder turn 2: 30 tickets)
- perm_boundary AccessDenied tail "because no permissions boundary allows the sqs:CreateQueue action" (assumed).
- iam_condition: newer S3 AccessDenied format and CloudTrail vpcEndpointId from memory (behaviour solid).
- Azure SQL error 47073 text abridged; StorageBlobLogs StatusText IpAuthorizationError (fairly sure).
- pe_no_record: Key Vault "Public network access is disabled…" / ForbiddenByConnection from memory.
- kv_firewall: App Service Standard→Premium v3 changes outbound IPs for some moves, not all.
- vpc_dns_attrs: Terraform module v4→v5 trigger invented (DNS attribute requirement documented).
- spot_evicted BidEvictedEvent layout, SNAT detector wording/~128 ports, SkuNotAvailable message: approximate.
- reservation_expired: Cost Explorer usage types simplified. Real S3 ranges in NAT-cost ticket replaced with documentation ranges.

## Networkle (turn 2: 30 tickets; all 72 root causes now used)
- wrong_port: "%SYS-6-LOGGINGHOST_STARTSTOP" text approximate.
- syn_backlog: ss Recv-Q 129 / Send-Q 128 reading for listeners; netstat -s wording from memory; Linux drops SYNs when accept queue full.
- dns_truncated: flags 0x8780 and 512-byte reply assume no EDNS; partial answers in Info simplified.
- dhcp_exhausted: Windows DHCP "100 percent full" text approximate, no event ID.
- Verify: KDC_ERR_CLIENT_REVOKED for locked accounts + 4740 fields; Cisco MACFLAP wording; vmkping -d -s 8972 and
  "giants" counter; VPC flow-log field order (invented account/ENI).
- Simplified: Nagle 40 ms (Linux delayed-ACK min); captive portal answering all DNS; Windows interface-metric/NRPT
  explanation; mTLS "Certificates Length: 0" + handshake_failure; cert details from openssl s_client (TLS 1.3 encrypts certs).
- mss_clamp also accepts mtu_blackhole.

## Windows Server & AD (turn 3: 30 tickets)
- gpo_disabled: gpresult "Filtering: Disabled (GPO)" for a GPO with its user half disabled (fairly sure).
- gpo_slow_link: slow-link message paraphrased, no event ID; "Software Installation: skipped (slow link)" illustrative.
- gpo_net_not_ready: event 1129 text from memory.
- spn_wrong_account: Security-Kerberos 4 (KRB_AP_ERR_MODIFIED); assumes IIS kernel-mode auth with default pool identity.
- protected_users: "ProtectedUserFailures-DomainController" log / event 100 from memory.
- account_disabled: 4768 0x12 also covers locked/expired; Enabled: False settles it.
- No event IDs given: DNS scavenging cycle, dhcp_unauthorized "not authorized to service clients", FSRM quota event.
- dfsr_staging: 4202/4204 (fairly confident); 32-largest-files staging guidance.
- ca_cert_expired: issued certs truncated at CA expiry (Microsoft CA default).

## SOC Analyst (turn 3: 30 tickets, 33% benign)
- tor_proxy ticket also accepts unapproved_software (kept: same fault). Change to "near" if you prefer.
- vssadmin `delete shadows /for=D: /oldest /quiet` and `create shadow`; NTDS copy from GLOBALROOT shadow path + reg save.
- Remote WMI output to \\127.0.0.1\ADMIN$\__<timestamp> (tool signature; timestamp invented).
- Entra logs: AiTM interactive sign-in from relay IP (layout simplified); "MFA requirement satisfied by claim in the token"
  paraphrased; legacy IMAP4 with CA "Not applied". 4771 0x18 (confident).
- Infostealer: Chrome "Login Data", "Local State", "Network\Cookies" + DPAPI (paths change between versions).
- Fake-captcha Win+R case tagged T1218.005 Mshta only (sub-technique for paste-to-run unsure).
- Earlier-step-visible cases (browser_cred_theft, token_theft_replay [shakiest], legacy_auth_abuse, persistence_run_key)
  answer the alerted activity with "near" hints.

## Virtualization & Storage (turn 3: 30 tickets; 64 of 65 root causes used)
- Hyper-V "CPU Wait Time Per Dispatch" (100 ns units, no official threshold; compared to baseline).
- `mpclaim -s -d` layout from memory.
- Paraphrased: Hyper-V "paused ... run out of disk space" (no ID); ESXi NFS lost/restored connection lines; NFS
  "Permission denied" vmkernel line.
- Fairly confident: "Failed to extend swap file...", resource pool insufficient memory, Hyper-V processor-features error,
  Resource-Exhaustion-Detector 2004.
- From memory: MSExchangeRepl 2034, iScsiPrt 34 (iScsiPrt 1/20 fairly sure); vssadmin "[9] Failed".
- Varies by product: QLogic ql2xmaxqdepth default 32; MAC learning vs promiscuous/forged transmits; RAID rebuild priority.
- Veeam-style SAN failover message from memory; `vdf -h` layout approximate.
- resource_pool_shares renamed "Resource pool shares misconfigured (large pool starved)".

## Kubernetes (turn 3: 30 tickets; all 70 root causes used)
- pid_pressure: PIDPressure condition text / zombie counting from memory; no pid eviction message quoted.
- priority_preempted: "Preempted by pod <uid> on node <node>" (recent versions; older wording differs).
- Reconstructed wording: "references non-existent secret key: ca.crt"; "container has runAsNonRoot and image will run as
  root (pod: …, container: …)"; Kyverno webhook name/URL; PodSecurity "restricted:latest" violation list; cert-manager challenge message.
- pod_cidr_overlap: ERP server reachable from an outside jump host (nodes route the overlapping range into the cluster).
- app_localhost_bind relies on `flask run` binding 127.0.0.1 by default (documented).

## Cloud: Azure & AWS (turn 3: 30 tickets; all 74 original root causes used)
- Deployment-stack deny-assignment error wording from memory.
- Conditional Access: sign-in table simplified; scoping of "Microsoft Admin Portals" + "Windows Azure Service Management API"
  for guests with trusted-location exclusion uncertain.
- VM auto-shutdown: Microsoft.DevTestLab/schedules / ComputeVmShutdownTask believed accurate; Activity Log caller omitted.
- AKS image pull: kubelet 401 and `az aks check-acr` output approximate; ticket also accepts rbac_missing.
- Key Vault "Operation get is not allowed on a disabled secret" / SecretDisabled believed real; "OtherReasons" approximate.
- Lambda "Runtime exited with error: signal: killed" real; behaviour varies by runtime.
- S3 expired presigned URL XML and InvalidObjectState wording from memory; BPA RestrictPublicBuckets behaviour confident.
- Cost usage types / Azure meter names close but may differ. Subnet-full arithmetic simplified.

## Linux (linux-d, turn 2: 40 tickets)
- mv'd binary keeps user_home_t → systemd 203/EXEC (widely reported; AVC line reconstructed).
- NetworkManager 'unmanaged-user-conf' reason for NM_CONTROLLED=no (from memory); RHEL 9 lacks network-scripts (solid).
- From memory: MariaDB max_open_files message; filebeat harvester permission denied; 'Job type reload is not applicable';
  Debian "invoke-rc.d: policy-rc.d denied execution of start."
- pstore file names (dmesg-efi-*) and log prefix approximate.
- fdinfo flags 0100001 (O_LARGEFILE + O_WRONLY, no append): worth a glance.
- ninja default jobs: nproc+2 on >2 CPUs (34 on a 32-core box).
- Central AuthorizedKeysFile /etc/ssh/keys/%u classed as sshd_no_pubkey (near: ssh_key_missing). Confirm category.

## Linux (linux-a, turn 2: 40 tickets)
- sudo: `@includedir` arrived in 1.9.1 (syntax error on CentOS 7's 1.8.23); removing `#` from `#includedir` → parse error.
- sudo host rule message "carol is not allowed to run sudo on db07.  This incident will be reported." (assumed).
- resolv.conf `nameserver 10.0.9.53, 10.0.9.54` ignored → glibc falls back to 127.0.0.1 (fairly sure).
- Postfix delays= with IPv6 connect timeout then IPv4 success: 30 s placed in "c" field (unsure).
- blackbox_exporter default preferred_ip_protocol ip6 with fallback; debug lines paraphrased.
- Check: PyJWT "ImmatureSignatureError: The token is not yet valid (iat)"; JVM native SIGSEGV → status=6/ABRT;
  git non-executable hook hint; cloud-init "ci-info: Authorized keys from ..."; Apache AH00052; util-linux
  "WARNING: source write-protected, mounted read-only".
- Two crond_stopped cases also accept not_enabled (stopped + disabled).

## Linux (linux-c, turn 2: 34 tickets)
- Least sure of: HAProxy health-check log line; nginx `[crit] ... (28: No space left on device) while reading upstream`;
  Prometheus TSDB error lines; kubectl memcache.go prefix; npm ENOSPC block; `restic invoked oom-killer: gfp_mask=...`.
- Flask-in-Docker: curl error omitted (reset vs empty reply unsure).
- UEFI case: firmware boot-menu text paraphrased; relies on Debian not installing EFI/BOOT/BOOTX64.EFI by default.
- /var/tmp inode case assumes no boot-time cleanup and 761 days uptime.
- dnsmasq without bind-interfaces clashing with systemd-resolved stub (widely reported).

## Linux (linux-c, final file: 17 tickets)
- OVMF console text (`BdsDxe: failed to load Boot0001 ... Not Found`, "No bootable option or device was found", PXE-E16).
- grub-install "no BIOS Boot Partition; embedding won't be possible" (fairly confident); follow-on "cross-disk install" error unsure.
- MariaDB "Disk full (...); waiting for someone to free some space..." errno 28 format.
- Ansible become timeout assumes ~20 s DNS timeout vs Ansible's 12 s.
- oom-killer gfp_mask text typical, unchecked. KillMode=process case assumes daemon hands socket to workers.
- static_ip_wrong (VM given gateway's address) also accepts lxc_duplicate_ip.

## Linux (linux-a, final file: 9 tickets)
- sftp read-only write shown only as "remote open(...): Failure" (no specific code in OpenSSH sftp).
- pkill case: SIGTERM'd main process treated as clean stop ("inactive (dead)", no restart); "code=killed, signal=TERM".
- From memory: SAS smartctl "Elements in grown defect list" / "Total uncorrected errors"; ext4_mb_generate_buddy line 1218.
- wget "failed: Connection timed out." from memory.

## Linux (linux-d, final file: 6 tickets)
- cloud-init: new instance ID rebuilding 50-cloud-init.yaml (fairly sure); journal line paraphrased.
- BIND AVC comm="isc-net-0000" (thread name varies; "named" also plausible).
- Panic traces invented; netconsole UDP 6666 / received format illustrative. Switch err-disabled details invented but typical.

## Helpdesk (helpdesk-b, files 2-3: 40 tickets)
- Dell iDRAC MEM0701 wording sure; MEM0001 from memory; WHEA-Logger line paraphrased, no event ID.
- Hyper-V "Paused-Critical" when host storage fills (quick look).
- Outlook "This add-in caused Outlook to start slowly (38.42 seconds)" approximate.
- NPS 6273 reason code 16 text (believed accurate).
- Event 1001 shown as "0x00000124 (WHEA_UNCORRECTABLE_ERROR)": real text lists only hex + params (also in b-1 cases).
- Fairly confident: 0x8007052E, 0x000006BA, 0x80072EE7. Docker "failed to register layer: mkdir ... no space left" simplified.
- npm ENOSPC and df -i output approximate (df headers omitted).
- SPF permerror: 8 includes expanding to 13 lookups via nesting (consistent; maybe show record explicitly).
- Invented product names: ExampleSign, CRMConnect, ExampleClassify, PrintTrackAgent.

## Helpdesk (helpdesk-b, final file: 20 tickets)
- "The system cannot contact a domain controller to service the authentication request..." (believed real).
- Outlook "experienced a serious problem with the '...' add-in" dialog approximate.
- 0x80070570 meaning correct; surrounding task-sequence log lines invented.
- WinSCP "Host key does not match the configured key" approximate; fingerprints placeholders.
- Exchange open relay: ms-Exch-SMTP-Accept-Any-Recipient (believed accurate).
- FSRM ransomware: no event ID; auto "deny share access" is a common script, not built-in.
- ESXi ransomware chain generic; df/dmesg outputs trimmed; blocklist names fictional.

## Helpdesk (helpdesk-a, turn 1: 40 tickets)
- stp_loop (Windows Network Bridge across laptop + dock): BPDU guard may not catch it if the bridge sends no BPDUs.
- stp_loop: Cisco %SW_MATM-4-MACFLAP_NOTIF lines from memory.
- mtu: ~50 bytes overlay overhead → 1422/1423 ping limit with 1600 design MTU (Geneve can be larger).
- trust_broken: restored computer object from AD Recycle Bin may not keep a usable machine password (rejoin offered).
- db_blocking: offline clustered-index rebuild Sch-M lock → LCK_M_SCH_S waits.
- Skim: AADSTS 53003/53000/50076; WAS 5021/5057/5011/5002; User Profile Service 1508/1500/1542; disk 7/51/153;
  NDR "550 5.1.8 Access denied, bad outbound sender".
- failed_disk "no bootable device": firmware/diagnostics output generic.

## Week batch, all packs (2026-12-19: 7 tickets per pack, 35 total)
- Network: Wireshark "Client Hello (SNI=…)" info-column format is Wireshark 4.2+; SD-WAN "strip TCP options" profile is generic,
  not a real product's setting; Windows NTP client shown as "NTP Version 3, client".
- Windows Server: RD Licensing Diagnoser warning text paraphrased (RemoteConnectionManager grace-expired events cited without IDs);
  Hyper-V-Worker "paused because it has run out of disk space" wording from memory, no event ID; Event 1194 text shortened
  (-1073741790 = 0xC0000022, access denied); SQL Setup "Restart computer" rule wording believed correct.
  New look-alikes: rds_lic_server_unreachable, rds_cals_exhausted.
- Linux: default http_port_t list (80, 81, 443, 488, 8008, 8009, 8443, 9000) from memory; makeself "selfgz" temp dir name;
  array GUI battery/write-through wording generic.
- Helpdesk: Kernel-Boot Event 27 boot type 0x1 = hybrid boot / Fast Startup (fairly sure); phone camera and app storage
  messages paraphrased; Kernel-PnP dock message illustrative.

## January batch, all packs (2026-12-24: 10 tickets per pack, 50 total)
- Helpdesk: vendor names for charge thresholds ("Custom 75/80%") differ per laptop brand; beep code (1 long, 2 short = video) is
  board-specific; WLAN-AutoConfig failure reason paraphrased.
- Linux: dracut and lsinitrd output shortened; http_cache_port_t as the label for 8080 from memory.
- Windows Server: 90-day temporary Per Device RDS licence and the licensing error texts from memory; RD Licensing Diagnoser text
  paraphrased; "% Processor Performance" figures illustrative; LBFO static-team MAC flapping generic.
- Network: Wireshark info columns shortened, "[Truncated]" marker simplified; PAT pool log line generic, not a real product's.
- Cloud: S3 BlockPublicPolicy error text shortened; expired role session shown as "ExpiredToken" for presigned URLs.
