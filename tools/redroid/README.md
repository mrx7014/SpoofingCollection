# Redroid multi-device setup

Run many SpoofingCollection profiles as separate Redroid containers on a server.

## Quick start

```bash
# Generate compose file (ports 5555+)
python3 tools/redroid/generate_compose.py

# Start all (or a subset)
docker compose -f docker-compose.redroid.yml up -d pixel11pro oneplus15 xiaomi15

# Connect
adb connect <server>:5555   # first device
adb connect <server>:5556   # second, etc.
```

## Requirements

- Docker with privileged mode
- Redroid image (default: `redroid/redroid:12.0.0_64only-latest`)
- Magisk + LSPosed inside the image if you want the full Java hooks  
  (the Magisk module volume only works if Magisk is present)

## Options

```bash
python3 tools/redroid/generate_compose.py --port-start 5600 --image my-redroid-magisk:latest
```

Each service mounts `devices/<Device>-Spoofer/Module` into `/data/adb/modules/<short>`.

## Notes

- Only identity props from the Magisk module are applied unless LSPosed is also running.
- Do not expose ADB ports publicly without authentication.
- Screen size / DPI can be adjusted in the generator or by editing the compose file.


## Web access

Generate a dashboard + scrcpy-web proxies:

```bash
python3 tools/redroid/generate_web.py
docker compose -f docker-compose.web.yml up -d
```

- Dashboard: http://<server>:8080
- Each device gets a scrcpy-web port starting at 8000

The HTML dashboard automatically uses the current hostname for links.
