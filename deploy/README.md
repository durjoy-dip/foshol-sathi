# Azure Container Apps deployment and release runbook

The first production image used application checkpoint
`3b59dd02e2b4c61a37fc80a00dbf89b980539fd1`.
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
The local Docker image ID identifies the locally tested image. With Docker's
containerd image store it can be the OCI index digest. A single-platform push
publishes the platform manifest, whose digest can differ. Verify that the
local Linux/amd64 manifest and the pushed manifest reference the same image
configuration and ordered layers. Then supply the verified registry manifest
digest to the Azure template. [Docker image digests](https://docs.docker.com/dhi/explore/security-concepts/digests/)

## Supervised-demo release on the existing app

Run these blocks in order from the repository root in a dedicated Bash shell.
The application commit is separate from this runbook commit. The existing
East Asia deployment uses single-revision mode and keeps inactive revisions.
Use an image-only update to retain the existing ingress allowlist, identity,
secrets, probes, scale settings and Azure Files mount. The provisioning section
below is a reference for a new environment. [Azure revision behavior](https://learn.microsoft.com/en-us/azure/container-apps/revisions)

### Build and verify locally

Check where the Docker daemon stores its data and how much free space that
filesystem has before building. The previous local image occupied 2.28 GB
and the post-build cache was 4.33 GB, with shared layers. Preserve the existing
image and avoid broad image or volume pruning. Prefer reusing the build cache.

```bash
set -euo pipefail
FOSHOL_APP_SHA=097aa77f2fd4ee88394e1066e5031536222e877c
FOSHOL_LOCAL_IMAGE="foshol-sathi:$FOSHOL_APP_SHA"
FOSHOL_RELEASE_DIR=$(rtk proxy mktemp -d /tmp/foshol-demo-release-XXXXXX)
FOSHOL_CONTEXT="$FOSHOL_RELEASE_DIR/context"
FOSHOL_MODEL_DIR=models/checkpoints/advisory

rtk proxy df -h . /tmp
FOSHOL_DOCKER_ROOT=$(rtk proxy sudo docker info --format '{{.DockerRootDir}}')
rtk proxy sudo df -h "$FOSHOL_DOCKER_ROOT"
rtk proxy sudo docker system df
rtk proxy mkdir -p "$FOSHOL_CONTEXT/$FOSHOL_MODEL_DIR"
rtk proxy git archive "$FOSHOL_APP_SHA" -- .dockerignore Dockerfile pyproject.toml uv.lock \
  apps/web/index.html apps/web/package.json apps/web/package-lock.json apps/web/public \
  apps/web/src apps/web/tsconfig.json apps/web/vite.config.ts content \
  services/__init__.py services/api ml/__init__.py ml/common.py ml/class_map.json ml/models.lock.json \
  | rtk proxy tar -xf - -C "$FOSHOL_CONTEXT"
for FOSHOL_MODEL_FILE in README.md config.json model.safetensors special_tokens_map.json \
  tokenizer.json tokenizer_config.json; do
  rtk proxy install -m 0644 "$FOSHOL_MODEL_DIR/$FOSHOL_MODEL_FILE" "$FOSHOL_CONTEXT/$FOSHOL_MODEL_DIR/"
done

rtk proxy sudo docker build --platform linux/amd64 \
  --provenance=false --sbom=false \
  --label "org.opencontainers.image.revision=$FOSHOL_APP_SHA" \
  --tag "$FOSHOL_LOCAL_IMAGE" "$FOSHOL_CONTEXT"
rtk proxy sudo docker image inspect --platform linux/amd64 \
  --format '{{.Architecture}} {{.Config.User}} {{.Size}} bytes' "$FOSHOL_LOCAL_IMAGE"
FOSHOL_CONTAINER="foshol-demo-check-${FOSHOL_APP_SHA:0:12}"
rtk proxy sudo docker run --rm -d --name "$FOSHOL_CONTAINER" \
  --cpus=2 --memory=4g --publish 127.0.0.1:18080:8080 "$FOSHOL_LOCAL_IMAGE"
```

The local smoke test uses weather-disabled mode to avoid a duplicate MET
retrieval. The existing fixture-based tests cover forecast aggregation and
provider cooldowns. Open `http://127.0.0.1:18080` for the three-crop workflow,
the assistant, the calendar and crop health. Verify the Bangla source-lookup
label if the first request times out during model load. Wait for that
inference to finish and confirm a warm request returns `ai_selection`.

```bash
FOSHOL_LOCAL=http://127.0.0.1:18080
rtk proxy curl -fsS --retry 10 --retry-connrefused --retry-delay 2 --max-time 10 \
  "$FOSHOL_LOCAL/readyz" | rtk proxy jq -e '.status == "ready" and .ai_configured'
rtk proxy sudo docker exec "$FOSHOL_CONTAINER" python -c 'import PIL; assert PIL.__version__ == "13.0.0"'
rtk proxy curl -fsS --max-time 30 \
  -F crop=tomato -F district_id=dhaka -F growth_stage=unknown -F 'symptoms=[]' \
  "$FOSHOL_LOCAL/api/v1/analyze" | rtk proxy jq '{ai: .ai.mode, crop, weather: .weather.status}'
rtk proxy curl -fsS --max-time 25 \
  --json '{"crop":"tomato","district_id":"dhaka","question":"মাটি শুকনো কিনা জানি না। সেচ দেব?"}' \
  "$FOSHOL_LOCAL/api/v1/assistant" | rtk proxy jq -e \
    '.status == "clarify" and .context.topic == "soil_confirmation" and
     (.context.requires_crop_confirmation | not) and (.advice | length == 0)'
```

After the browser walkthrough, submit a warm advisory before stopping the
test container.

```bash
rtk proxy curl -fsS --max-time 30 \
  -F crop=tomato -F district_id=dhaka -F growth_stage=unknown -F 'symptoms=[]' \
  "$FOSHOL_LOCAL/api/v1/analyze" | rtk proxy jq -e '.ai.mode == "ai_selection"'
rtk proxy sudo docker stop "$FOSHOL_CONTAINER"
```

### Push the tested image and verify the digest

Use the signed-in Azure account for ACR and a temporary Docker config for
its short-lived token. Preserve the rollback tag `3b59dd0` and its digest.

```bash
FOSHOL_RG=rg-foshol-sathi-eastasia
FOSHOL_APP=foshol-sathi
FOSHOL_ACR=acrfosholsathi677f7882
FOSHOL_REGISTRY="$FOSHOL_ACR.azurecr.io"
FOSHOL_REPO="$FOSHOL_REGISTRY/foshol-sathi"
FOSHOL_PREVIOUS_REVISION=foshol-sathi--htas2mx
FOSHOL_PREVIOUS_DIGEST=sha256:7aebdca37775bc9b4cde8475c9ad3abcc2c217ede587e39b20c0352eb7c5b309
FOSHOL_PREVIOUS_IMAGE="$FOSHOL_REPO@$FOSHOL_PREVIOUS_DIGEST"
FOSHOL_TAGGED_IMAGE="$FOSHOL_REPO:$FOSHOL_APP_SHA"
FOSHOL_DOCKER_CONFIG="$FOSHOL_RELEASE_DIR/docker-config"

rtk proxy az acr manifest show-metadata --registry "$FOSHOL_ACR" \
  --name "foshol-sathi@$FOSHOL_PREVIOUS_DIGEST" --query '{digest:digest,tags:tags}' -o json
rtk proxy install -d -m 0700 "$FOSHOL_DOCKER_CONFIG"
rtk proxy sudo -v
rtk proxy az acr login --name "$FOSHOL_ACR" --expose-token --query accessToken -o tsv \
  | rtk proxy sudo docker --config "$FOSHOL_DOCKER_CONFIG" login "$FOSHOL_REGISTRY" \
      --username 00000000-0000-0000-0000-000000000000 --password-stdin
rtk proxy sudo docker image tag "$FOSHOL_LOCAL_IMAGE" "$FOSHOL_TAGGED_IMAGE"
rtk proxy sudo docker --config "$FOSHOL_DOCKER_CONFIG" image push --platform linux/amd64 \
  "$FOSHOL_TAGGED_IMAGE" | rtk proxy tee "$FOSHOL_RELEASE_DIR/push.txt"
FOSHOL_DIGEST=$(rtk proxy az acr manifest show-metadata --registry "$FOSHOL_ACR" \
  --name "foshol-sathi:$FOSHOL_APP_SHA" --query digest -o tsv)
[[ "$FOSHOL_DIGEST" =~ ^sha256:[a-f0-9]{64}$ ]]
rtk proxy rg -F "digest: $FOSHOL_DIGEST " "$FOSHOL_RELEASE_DIR/push.txt"
FOSHOL_TARGET="$FOSHOL_REPO@$FOSHOL_DIGEST"

rtk proxy sudo docker --config "$FOSHOL_DOCKER_CONFIG" image pull --platform linux/amd64 "$FOSHOL_TARGET"
for FOSHOL_CHECK_IMAGE in "$FOSHOL_LOCAL_IMAGE" "$FOSHOL_TARGET"; do
  rtk proxy sudo docker image inspect --platform linux/amd64 \
    --format '{{.Id}} {{json .RootFS.Layers}}' "$FOSHOL_CHECK_IMAGE"
done | rtk proxy tee "$FOSHOL_RELEASE_DIR/image-identities.txt"
test "$(rtk proxy sort -u "$FOSHOL_RELEASE_DIR/image-identities.txt" | rtk proxy wc -l)" -eq 1
rtk proxy sudo docker --config "$FOSHOL_DOCKER_CONFIG" logout "$FOSHOL_REGISTRY"
```

### Update and verify the existing app

Run the update after the local smoke and digest checks pass. Single-revision
mode keeps the prior revision serving while the new revision becomes ready.
The prior revision and manifest remain available for rollback.

```bash
FOSHOL_AZ_ARGS=(--resource-group "$FOSHOL_RG" --name "$FOSHOL_APP" --only-show-errors)
FOSHOL_REVISION_QUERY='{latest:properties.latestRevisionName,ready:properties.latestReadyRevisionName,image:properties.template.containers[0].image}'
FOSHOL_CONFIG_QUERY='{identity:identity, settings:properties.{mode:configuration.activeRevisionsMode,ingress:configuration.ingress,registries:configuration.registries,secrets:configuration.secrets[].name,scale:template.scale,volumes:template.volumes,containers:template.containers[].{name:name,resources:resources,probes:probes,volumeMounts:volumeMounts}}}'
FOSHOL_SUFFIX="demo-${FOSHOL_APP_SHA:0:12}"
rtk proxy az containerapp show "${FOSHOL_AZ_ARGS[@]}" --query "$FOSHOL_REVISION_QUERY" \
  | rtk proxy jq -e --arg rev "$FOSHOL_PREVIOUS_REVISION" --arg image "$FOSHOL_PREVIOUS_IMAGE" \
      '.latest == $rev and .ready == $rev and .image == $image'
rtk proxy az containerapp show "${FOSHOL_AZ_ARGS[@]}" --query "$FOSHOL_CONFIG_QUERY" \
  | rtk proxy jq -S . > "$FOSHOL_RELEASE_DIR/config-before.json"

rtk proxy az containerapp update "${FOSHOL_AZ_ARGS[@]}" --image "$FOSHOL_TARGET" \
  --revision-suffix "$FOSHOL_SUFFIX" --query "$FOSHOL_REVISION_QUERY"
rtk proxy az containerapp show "${FOSHOL_AZ_ARGS[@]}" --query "$FOSHOL_CONFIG_QUERY" \
  | rtk proxy jq -S . > "$FOSHOL_RELEASE_DIR/config-after.json"
rtk proxy diff -u "$FOSHOL_RELEASE_DIR/config-before.json" "$FOSHOL_RELEASE_DIR/config-after.json"
rtk proxy az containerapp revision show "${FOSHOL_AZ_ARGS[@]}" --revision "$FOSHOL_PREVIOUS_REVISION" \
  --query '{name:name,image:properties.template.containers[0].image,active:properties.active}'
rtk proxy az containerapp show "${FOSHOL_AZ_ARGS[@]}" --query "$FOSHOL_REVISION_QUERY" \
  | rtk proxy jq -e --arg rev "$FOSHOL_APP--$FOSHOL_SUFFIX" --arg image "$FOSHOL_TARGET" \
      '.latest == $rev and .ready == $rev and .image == $image'
```

From the allowlisted network, confirm the latest and ready revision names
match and verify HTTPS, `/readyz`, the homepage and the competition workflow.
Warm the model with a normal Dhaka advisory and check for `ai_selection`
before the demo. Check the forecast date and timestamps on the cached response.
Keep provider cooldowns in place.

```bash
FOSHOL_HOST=$(rtk proxy az containerapp show "${FOSHOL_AZ_ARGS[@]}" \
  --query properties.configuration.ingress.fqdn -o tsv)
FOSHOL_PROD="https://$FOSHOL_HOST"
rtk proxy curl -fsS --max-time 90 "$FOSHOL_PROD/readyz" \
  | rtk proxy jq -e '.status == "ready" and .ai_configured'
rtk proxy curl -fsS --max-time 25 \
  --json '{"crop":"tomato","district_id":"dhaka","question":"আগামীকাল বৃষ্টি হবে?"}' \
  "$FOSHOL_PROD/api/v1/assistant" \
  | rtk proxy jq '{ai: .ai.mode, weather: .weather.status, day: .weather.calendar_day, retrieved: .weather.retrieved_at}'
```

If application smoke fails after traffic moves, roll back with the recorded
digest as another image-only revision, then repeat the readiness and
workflow checks.

```bash
rtk proxy az containerapp update "${FOSHOL_AZ_ARGS[@]}" --image "$FOSHOL_PREVIOUS_IMAGE" \
  --revision-suffix "rollback-$(rtk proxy date -u +%Y%m%d%H%M%S)" --query "$FOSHOL_REVISION_QUERY"
```

## Recommended Azure configuration

Use the Consumption profile in a WorkloadProfiles environment in East Asia.
The app template references that environment, a private registry in the same
region, and a user-assigned managed identity with image pull rights. It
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

### Provisioning reference for a new environment

Confirm the subscription, spending limit, permitted region and available
managed-environment quota. Create the environment with both settings explicit.
With a CLI version that supports the environment-mode flag, use the following
command after setting `FOSHOL_RESOURCE_GROUP` and `FOSHOL_ENVIRONMENT`.

```bash
rtk proxy az containerapp env create \
  --resource-group "$FOSHOL_RESOURCE_GROUP" --name "$FOSHOL_ENVIRONMENT" \
  --location eastasia --environment-mode WorkloadProfiles --logs-destination none
```

[Azure CLI environment creation](https://learn.microsoft.com/en-us/cli/azure/containerapp/env?view=azure-cli-latest#az-containerapp-env-create)

For ARM provisioning, use `Microsoft.App/managedEnvironments@2026-07-01`
with `properties.environmentMode` set to `WorkloadProfiles` and a single
`workloadProfiles` entry with `name` and `workloadProfileType` both set to
`Consumption`. To leave log export disabled, set `appLogsConfiguration` to
`{"destination":null,"logAnalyticsConfiguration":null}`. If the mode is
omitted, Azure can create an Express environment that still lists a
Consumption profile. Express rejects Azure Files mounts.
[Managed Environments REST API](https://learn.microsoft.com/en-us/rest/api/resource-manager/containerapps/managed-environments/create-or-update?view=rest-resource-manager-containerapps-2026-07-01) · [Express environment limitations](https://learn.microsoft.com/en-us/azure/container-apps/express-overview)

Read back the actual mode and profile after provisioning.

```bash
FOSHOL_ENVIRONMENT_ID=$(rtk proxy az containerapp env show \
  --resource-group "$FOSHOL_RESOURCE_GROUP" --name "$FOSHOL_ENVIRONMENT" \
  --query id --output tsv)
rtk proxy az rest --method get \
  --url "https://management.azure.com${FOSHOL_ENVIRONMENT_ID}?api-version=2026-07-01" \
  --query 'properties.{state:provisioningState,mode:environmentMode,profiles:workloadProfiles}'
```

Require `Succeeded`, `WorkloadProfiles` and the Consumption profile. Register
the existing or separately provisioned `met-cache` Azure Files share as
`weather-cache` with `ReadWrite` access and verify the registration without
printing the storage account key.

```bash
rtk proxy az rest --method get \
  --url "https://management.azure.com${FOSHOL_ENVIRONMENT_ID}/storages/weather-cache?api-version=2025-01-01" \
  --query 'properties.azureFile.{account:accountName,share:shareName,access:accessMode}'
```

Complete these checks before creating the registry or pushing the image. If
replacing an Express environment, obtain approval and verify that zero apps and
jobs reference it. Preserve the storage account and share. Wait for the old
environment to disappear and for Azure to release the quota before creating
the replacement. Check both `ExpressEnvironmentCount` and
`ManagedEnvironmentCount` through the location usage endpoint.

```bash
FOSHOL_SUBSCRIPTION_ID=$(rtk proxy az account show --query id --output tsv)
rtk proxy az rest --method get \
  --url "https://management.azure.com/subscriptions/${FOSHOL_SUBSCRIPTION_ID}/providers/Microsoft.App/locations/eastasia/usages?api-version=2024-03-01" \
  --query "value[?name.value=='ManagedEnvironmentCount' || name.value=='ExpressEnvironmentCount'].{quota:name.value,used:currentValue,limit:limit}"
```

Configure the registry pull identity, then supply the verified registry digest,
allowed CIDR and MET contact to the app template. After deployment, check HTTPS
and ingress restrictions, frontend assets, health and readiness, cold and warm
AI responses, a due MET refresh and cache reuse after scaling to zero.

### Azure for Students preflight on 18 November 2026

Azure CLI 2.93.0 confirmed an enabled Azure for Students subscription with
its spending limit on. After registration, `Microsoft.App`,
`Microsoft.ContainerRegistry`, `Microsoft.Storage` and
`Microsoft.ManagedIdentity` all reported `Registered`. The subscription's
allowed-region policy blocked Central India. East Asia passed provider and
policy preflight and showed a quota of one managed environment. Recheck
policy and quota before provisioning.
[Azure Container Apps quotas](https://learn.microsoft.com/en-us/azure/container-apps/quotas)

## Estimated monthly cost

East Asia retail rates in USD on 18 November 2026, assuming a 30-day month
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
cache was listed at $0.036/GB-month plus operation charges. The table excludes
storage operations, billable log ingestion, outbound transfer, taxes and
request charges above the free grant. An eligible replica kept warm for all
720 hours would cost about $46.66 at the idle list rate before credits or
any active usage. [Registry pricing](https://azure.microsoft.com/en-us/pricing/details/container-registry/) · [Azure Files pricing](https://azure.microsoft.com/en-us/pricing/details/storage/files/)
