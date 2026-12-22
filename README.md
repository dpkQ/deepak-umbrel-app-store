# Deepak Community App Store (Umbrel)

Community app store for umbrelOS. Add this repository URL in umbrelOS → App Store → Community App Stores:

https://github.com/dpksh22-art/deepak-umbrel-app-store

## Apps

| App | Id | Notes |
| --- | --- | --- |
| Telegram Drive | `deepak-teldrive` | TelDrive web UI + PostgreSQL · port 8799 · not an SMB mount |
| Blender | `deepak-blender` | linuxserver/blender 4.4.3 (HTTP) |
| Brave | `deepak-brave` | linuxserver/brave (Selkies) · port 8791 |
| OmniRoute | `deepak-omniroute` | diegosouzapw/omniroute 3.8.50 · port 20129 |
| OpenMAIC | `deepak-openmaic` | Prebuilt community image · port 8780 |
| OpenSEO | `deepak-openseo` | ghcr.io/every-app/open-seo · port 8781 |
| God's Eye View | `deepak-gods-eye-view` | Prebuilt community image · port 8782 |
| Laya | `deepak-laya` | ghcr.io/dpksh22-art/laya:0.3.21 CPU · port 8783 · POST /v1/systemone |
| Clixad | `deepak-clixad` | ghcr.io/dpksh22-art/clixad · browser terminal (ttyd) · port 7681 |
| n8n Sandbox | `deepak-n8n-sandbox` | n8n Assistant code sandbox · port 3200 |
| DeepSeek Harness | `deepak-deepseek-harness` | ghcr.io/dpksh22-art/deepseek-harness:0.2.2-rc.5 · dsh web UI, auto sign-in behind Umbrel login · port 8792 |
| KiroCrew | `deepak-kirocrew` | ghcr.io/kirodotdev/kirocrew:0.9.0 (official) · gateway dashboard, Kiro sign-in needed · port 8793 |
| OpenMausBot | `deepak-openmausbot` | ghcr.io/milind-soni/openmausbot:v0.1.184 (official) · MausBot server behind Caddy, pair with desktop app · port 8798 |

OpenMAIC, God's Eye View, and Laya use prebuilt images (Umbrel cannot reliably `build:` community apps). Laya's first start may download Hugging Face checkpoints (~10 GB disk, ~8 GB RAM). OpenSEO needs a DataForSEO API key for SEO data.
