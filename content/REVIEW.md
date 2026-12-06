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
