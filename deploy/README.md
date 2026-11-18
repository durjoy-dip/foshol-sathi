# Azure Container Apps release preparation

Application checkpoint `3b59dd02e2b4c61a37fc80a00dbf89b980539fd1` on `main`.
The production image serves the React build and FastAPI from the same origin
on port 8080 with one worker. It runs as UID/GID 10001. The Node, Python and
uv base images use digest pins. The build uses `npm ci` and the existing
`uv.lock` and verifies the Vite manifest, Dhaka time zone, CPU-only PyTorch
and all six files in the advisory model lock. The checkpoint is bundled for
offline inference. The build context excludes private data, research datasets,
evaluation manifests, audit reports, environment files and other model weights.

## Local Docker verification

Use Docker Engine with BuildKit and the locked checkpoint in
`models/checkpoints/advisory/`. If the checkpoint is absent, the existing
`python -m services.api.local_model fetch` command retrieves the pinned public
model. Supply the weather settings via a local Docker env file containing only
`WEATHER_ENABLED=true`, `MET_TERMS_ACCEPTED=true` and a legitimate
`MET_CONTACT`. Supply these values after accepting the provider terms. [MET Weather API terms](https://api.met.no/doc/TermsOfService)

Run from the repository root with `FOSHOL_WEATHER_ENV` set to that file's path.
On an Ubuntu installation where Docker requires elevated privileges, run the
Docker commands with `sudo`. Capture `docker system df` before and after the
build to measure storage changes, including build cache. Image inspect
reports the image size separately.

```bash
rtk proxy docker version
rtk proxy docker build --platform linux/amd64 --tag foshol-sathi:3b59dd0 .
rtk proxy docker image inspect --format '{{.Size}}' foshol-sathi:3b59dd0
rtk proxy docker run -d --name foshol-sathi-check --cpus=2 --memory=4g \
  --publish 127.0.0.1:8080:8080 --env-file "$FOSHOL_WEATHER_ENV" \
  --mount type=volume,source=foshol-weather-check,target=/app/data/private/met-cache \
  foshol-sathi:3b59dd0
rtk proxy curl --fail http://127.0.0.1:8080/readyz
rtk proxy docker stats foshol-sathi-check
```

Measure launch-to-`/readyz` separately from the first AI request. Open the UI,
check assets and credits, then run the documented competition workflow.
The three weather-page submissions and both assistant submissions should report
`ai.mode=ai_selection`. Confirm a valid forecast with retrieval timestamps,
the expected Bangladesh date for tomorrow, and a write to the weather cache.
For a fresh provider check, choose a supported district whose cooldown has
expired. Stop the local container after verification. [Competition workflow](../docs/PHASE85_DELIVERY.md#reproducible-demonstration-about-90-seconds)

### Docker verification on 18 November 2026

Docker 29.10.0 built and launched the Linux/amd64 image
`foshol-sathi:3b59dd0`. The local image ID was
`sha256:29d8c513a1f7587679db8eaaf729fa1c72ba26e55b4e79e309703e1b361a13ae`.
The daemon confirmed a limit of 2 vCPU and 4 GiB. Bicep v0.49.2 compiled the
app template offline.

| Check | Observed in Docker |
| --- | --- |
| Image contents | The offline audit verified CPU-only PyTorch, advisory model checksums, UID/GID 10001, the frontend manifest and exclusion of local secrets, raw data, reserved evaluation manifests and reports. |
| HTTP | Both health endpoints returned 200. All 45 referenced frontend asset paths and the photography credits responded. |
| Competition workflow | Chrome passed the three crop submissions, both assistant turns, crop switch, regional calendar and crop health. All five advisory submissions returned `ai_selection`. |
| Weather | The demo used the cached Dhaka forecast during its cooldown. A fresh MET retrieval for Rajshahi returned the 19 November 2026 Bangladesh calendar window and the assistant reported `ai_selection`. |
| Advisory gates | The crop mismatch, uncertain soil and unsupported afternoon forecast each returned no advice or forecast periods. |
| Startup | 1.45 s to readiness. The first AI-backed crop submission took 8.26 s, followed by 1.35 s and 1.51 s for the next two crops. |
| Size and disk accounting | `docker image inspect` reported 2,277,187,402 bytes. The post-build `docker system df` snapshot reported 2.277 GB in images and 4.33 GB in build cache, with 2.053 GB of cache reclaimable. Shared layers prevent treating these figures as an incremental disk total. |

The earlier isolated Linux run observed 761 MiB peak process RSS and up to
two logical CPUs. That RSS measurement applies to the isolated run. Azure's
image pull, provisioning and model load will need separate measurement.
The local Docker image ID identifies the locally tested image. Supply the
registry manifest digest to the Azure template after an authorized push.

## Recommended Azure configuration

Use the Consumption profile in Central India. The app template references a
workload-profiles environment, a private registry in the same region, and a
user-assigned managed identity with image pull rights. The app template
accepts the image SHA-256 digest and a secure parameter for the MET contact.
Enable registry authentication for Container Apps managed-identity pulls.
[Consumption profiles](https://learn.microsoft.com/en-us/azure/container-apps/workload-profiles-overview) · [Managed identity image pulls](https://learn.microsoft.com/en-us/azure/container-apps/managed-identity-image-pull)

The template uses the managed HTTPS endpoint and restricts initial ingress to
the supplied presenter or test-network IPv4 CIDR. Startup and readiness probe
`/readyz`. Liveness probes `/healthz`. Both connect to port 8080. The
application ignores forwarded IP headers so arbitrary values cannot influence
the rate limit. Access through managed ingress can share a proxy-address
quota. Keep the restricted audience for the first release and verify client
isolation through a controlled ingress or edge before opening the app
publicly. Container Apps appends its address information to `X-Forwarded-For`.
[Container Apps ingress](https://learn.microsoft.com/en-us/azure/container-apps/ingress-overview)

Start with **2 vCPU and 4 GiB, zero to one replica**. One replica preserves the
intended behavior of the per-process request limits. Set `keepWarm=true`
during a scheduled demo, confirm `ai_selection` with an advisory request in
advance, and allow time for the request quota to recover before presenting.
The weather cache uses a registered, writable Azure Files SMB volume to
preserve expiry and provider backoff across scale-to-zero and restarts.
Verify UID 10001 can write and atomically replace a file on the mount.
[Health probes](https://learn.microsoft.com/en-us/azure/container-apps/health-probes) · [Azure Files mounts](https://learn.microsoft.com/en-us/azure/container-apps/storage-mounts)

Before any authorized deployment, confirm the Azure subscription and region,
register the writable cache share on the environment, configure the registry
pull identity, and provide the allowed CIDR and MET contact at provisioning.
After a later authorized deployment, confirm HTTPS and
ingress restrictions, frontend assets, readiness, a cold and warm AI response,
and a due MET refresh with persistent cache writes.

### Azure for Students preflight on 18 November 2026

Azure CLI 2.93.0 confirmed an enabled Azure for Students subscription with
its spending limit on. After registration, `Microsoft.App`,
`Microsoft.ContainerRegistry`, `Microsoft.Storage` and
`Microsoft.ManagedIdentity` all reported `Registered`. The Central India
managed-environment quota increased from zero to one, with zero in use.
The Consumption profile was confirmed in the region.

After deployment approval, set up the environment, registry, pull identity
and weather-cache storage, then supply their references to the app template.
[Azure Container Apps quotas](https://learn.microsoft.com/en-us/azure/container-apps/quotas)

## Estimated monthly cost

Central India retail rates in USD on 18 November 2026, assuming a 30-day month
and an unused subscription grant of 180,000 vCPU-seconds, 360,000 GiB-seconds
and two million requests. At 2 vCPU and 4 GiB the grant covers 25 active
replica-hours. The active rate is about $0.216 per replica-hour after the
grant, and the idle rate is about $0.0648 per eligible replica-hour.
Scale-down cooldown time counts toward usage while a replica is running.
[Azure Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices) · [Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing)

| Usage | App compute | With a new Basic registry |
| --- | ---: | ---: |
| Up to 25 active hours, scale to zero otherwise | $0.00 | about $5 |
| 40 active hours, scale to zero otherwise | $3.24 | about $8.24 |
| 100 active hours, scale to zero otherwise | $16.20 | about $21.20 |

The Basic registry rate is about $0.1666/day. A standard LRS hot Azure Files
cache was listed at $0.03/GB-month plus operation charges. The table excludes
storage operations, billable log ingestion, outbound transfer, taxes and
request charges above the free grant. An eligible replica kept warm for all
720 hours would cost about $46.66 at the idle list rate before credits or
any active usage. [Registry pricing](https://azure.microsoft.com/en-us/pricing/details/container-registry/) · [Azure Files pricing](https://azure.microsoft.com/en-us/pricing/details/storage/files/)
