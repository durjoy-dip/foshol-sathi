#!/usr/bin/env bash
# jq filters below use jq variables supplied by --arg, not shell expansion.
# shellcheck disable=SC2016
# Run one named stage at a time from the repository root. Never changes ingress rules.
set -euo pipefail
umask 077
state=${FOSHOL_RELEASE_DIR:?Export a new private release directory and keep it for rollback}
[[ -d "$state" && -O "$state" && "$state" = /* ]] || exit 2
app=foshol-sathi
group=rg-foshol-sathi-eastasia
acr=acrfosholsathi677f7882
registry="$acr.azurecr.io"
repo="$registry/$app"
host=foshol-sathi.calmmoss-259d9ef3.eastasia.azurecontainerapps.io
azure=(--resource-group "$group" --name "$app" --only-show-errors)
platform=linux/amd64
stage=${1:-help}
trap 'echo "Release stage $stage stopped at line $LINENO. Retain $state." >&2' ERR

foshol_docker() { rtk proxy "${engine[@]}" "$@"; }
case "$stage" in
  build|smoke|push|verify-digest)
    engine=(docker)
    if ! foshol_docker info >/dev/null 2>&1; then
      rtk proxy sudo -v
      engine=(sudo docker)
    fi
    foshol_docker version --format '{{.Server.Version}}'
    sha=$(rtk proxy git rev-parse --verify HEAD)
    image="$app:$sha"
    tag="$repo:$sha"
    if [[ $stage != build ]]; then
      [[ $(<"$state/build") == "$sha" ]]
    fi
    ;;
esac

foshol_build() {
  local context="$state/context" model=models/checkpoints/advisory
  rtk proxy mkdir "$context"
  rtk proxy git archive "$sha" -- .dockerignore Dockerfile pyproject.toml uv.lock \
    apps/web/index.html apps/web/package.json apps/web/package-lock.json apps/web/public \
    apps/web/src apps/web/tsconfig.json apps/web/vite.config.ts content services ml/__init__.py \
    ml/common.py ml/class_map.json ml/models.lock.json | rtk proxy tar -x -C "$context"
  rtk proxy mkdir -p "$context/$model"
  rtk proxy jq -er '.files[].path' "$context/content/advisory-model.lock.json" >"$state/files"
  while IFS= read -r file; do
    [[ $file != */* ]]
    rtk proxy install -m 0644 "$model/$file" "$context/$model/"
  done <"$state/files"
  # The parent state directory stays private. Files copied into the container
  # must remain readable by the non-root runtime user.
  rtk proxy chmod -R a+rX "$context"
  foshol_docker build --platform "$platform" --provenance=false --sbom=false \
    --label "org.opencontainers.image.revision=$sha" --tag "$image" "$context"
  foshol_identity "$image" >"$state/local.json"
  rtk proxy jq -e --arg sha "$sha" '.Architecture=="amd64" and .Os=="linux" and
    .Config.User=="10001:10001" and .Config.Labels["org.opencontainers.image.revision"]==$sha' "$state/local.json"
  printf '%s\n' "$sha" >"$state/build"
}

foshol_identity() {
  # A local index ID can differ from the registry's single-platform manifest digest.
  foshol_docker image inspect --platform "$platform" "$1" |
    rtk proxy jq -ceS '.[0] | {Architecture,Os,Config,RootFS}'
}

foshol_ready() {
  rtk proxy curl -fsS --max-time 90 --retry 8 --retry-delay 3 --retry-all-errors --retry-max-time 150 \
    "$1/readyz" | rtk proxy jq -e '.status=="ready" and .ai_configured==true'
}

foshol_check() {
  local base=$1 weather=$2 reply mode attempt
  foshol_ready "$base"
  rtk proxy curl -fsS --max-time 30 -D "$state/headers" "$base/docs" -o "$state/docs.html"
  rtk proxy grep -Fq 'id="root"' "$state/docs.html"
  rtk proxy grep -Fiq 'Permissions-Policy: camera=(), geolocation=(), microphone=(self)' "$state/headers"
  rtk proxy curl -fsS --max-time 30 "$base/api/docs" -o "$state/swagger.html"
  rtk proxy grep -Fq 'swagger-ui' "$state/swagger.html"
  rtk proxy curl -fsS --max-time 30 "$base/api/v1/system-summary" |
    rtk proxy jq -e --argjson weather "$weather" '
      .ai_configured and .weather_enabled==$weather and .photo_upload_policy=="disabled" and
      .district_count==64 and .crop_count==3 and .disease_image_count==21 and
      .mcp_tool_count==6 and (.mcp_resources|length)==2'
  rtk proxy curl -fsS --max-time 30 -H 'Accept: application/json, text/event-stream' \
    --json '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"triage_crop_health","arguments":{"crop":"aman","growth_stage":"vegetative","symptoms":["spots"],"context_answers":{"spread":"widespread","soil":"wet","irrigation":"recent"}}}}' "$base/mcp" |
    rtk proxy jq -e '.result.structuredContent | .triage_level=="escalate" and has("diagnosis") and
      .diagnosis==null and .prescription_issued==false and (.sources|length)>0'
  rtk proxy curl -fsS --max-time 30 --json '{"crop":"tomato","district_id":"dhaka","question":"মাটি শুকনো কিনা জানি না। সেচ দেব?"}' \
    "$base/api/v1/assistant" | rtk proxy jq -e '.status=="clarify" and .context.topic=="soil_confirmation" and (.advice|length)==0'
  for attempt in 1 2; do
    reply=$(rtk proxy curl -fsS --max-time 35 -F crop=tomato -F district_id=dhaka \
      -F growth_stage=vegetative -F 'symptoms=["spots","waterlogged"]' "$base/api/v1/analyze")
    rtk proxy jq -e '.status=="unknown" and .advice[0].id=="drainage" and (.sources|length)>0' <<<"$reply"
    mode=$(rtk proxy jq -er '.ai.mode' <<<"$reply")
    rtk proxy jq '{ai:.ai.mode,weather:.weather.status,retrieved:.weather.retrieved_at}' <<<"$reply"
    if [[ $mode == ai_selection ]]; then break; fi
    if [[ $attempt == 1 ]]; then rtk proxy sleep 10; fi
  done
  [[ $mode == ai_selection ]]
  rtk proxy jq -e --argjson enabled "$weather" 'if $enabled then
    .weather.status=="available" and .weather.retrieved_at!=null and (.weather.periods|length)>0
    else .weather.status=="disabled" end' <<<"$reply"
}

foshol_smoke() {
  foshol_identity "$image" | rtk proxy cmp "$state/local.json" -
  container=$(foshol_docker run --rm -d --platform "$platform" --cpus=2 --memory=4g \
    -e WEATHER_ENABLED=false -p 127.0.0.1:18080:8080 "$image")
  trap 'foshol_docker stop "$container" >/dev/null' EXIT
  rtk proxy sleep 3
  foshol_check http://127.0.0.1:18080 false
  printf '%s\n' "$sha" >"$state/tested"
}

foshol_registry() {
  [[ $(<"$state/tested") == "$sha" ]]
  auth=$(rtk proxy mktemp -d "$state/auth.XXXXXXXX")
  trap 'foshol_docker --config "$auth" logout "$registry" >/dev/null' EXIT
  rtk proxy az acr login --name "$acr" --expose-token --query accessToken -o tsv |
    foshol_docker --config "$auth" login "$registry" --username 00000000-0000-0000-0000-000000000000 --password-stdin
}

foshol_digest() {
  rtk proxy az acr manifest show-metadata -r "$acr" -n "$1" --only-show-errors --query digest -o tsv
}

foshol_push() {
  foshol_identity "$image" | rtk proxy cmp "$state/local.json" -
  foshol_registry
  foshol_docker image tag "$image" "$tag"
  foshol_docker --config "$auth" image push --platform "$platform" "$tag" | rtk proxy tee "$state/push.log"
}

foshol_verify_digest() {
  local digest
  digest=$(foshol_digest "$app:$sha")
  [[ $digest =~ ^sha256:[0-9a-f]{64}$ ]]
  rtk proxy grep -F "digest: $digest " "$state/push.log"
  foshol_registry
  foshol_docker --config "$auth" image pull --platform "$platform" "$repo@$digest"
  foshol_identity "$repo@$digest" | rtk proxy cmp "$state/local.json" -
  printf '%s\n' "$repo@$digest" | rtk proxy tee "$state/target"
}

foshol_snapshot() {
  # Keep deployment metadata only. Never write Azure secret values to disk.
  rtk proxy az containerapp show "${azure[@]}" -o json |
    rtk proxy jq -eS --arg host "$host" '
      .properties as $p | $p.template.containers as $c |
      select($p.configuration.ingress.fqdn==$host and $p.configuration.ingress.allowInsecure!=true
        and ($p.configuration.activeRevisionsMode|ascii_downcase)=="single"
        and ($c|length)==1) |
      ($c[0].env // [] | map({key:.name,value:.value}) | from_entries) as $env |
      {id,latest:$p.latestRevisionName,ready:$p.latestReadyRevisionName,image:$c[0].image,
       clientIp:$env.AZURE_INGRESS_CLIENT_IP,proxy:($env.TRUSTED_PROXY_IPS // ""),
       guard:{identity,ingress:$p.configuration.ingress,scale:$p.template.scale,
         resources:$c[0].resources,probes:$c[0].probes,volumes:$p.template.volumes,
         mounts:$c[0].volumeMounts,secretNames:[$p.configuration.secrets[]?.name]}}'
}

foshol_check_image() {
  local digest=${1##*@}
  [[ $digest =~ ^sha256:[0-9a-f]{64}$ && $1 == "$repo@$digest" ]]
  [[ $(foshol_digest "$app@$digest") == "$digest" ]]
}

foshol_wait() {
  local expected=$1 revision=$2 ip=$3
  for _ in {1..60}; do
    foshol_snapshot >"$state/current.json"
    if rtk proxy jq -e --arg rev "$revision" --arg image "$expected" \
      '.latest==$rev and .ready==$rev and .image==$image' "$state/current.json" >/dev/null; then
      rtk proxy jq -e --slurpfile before "$state/before.json" --argjson ip "$ip" '
        .id==$before[0].id and .guard==$before[0].guard and .proxy==$before[0].proxy and .clientIp==$ip
      ' "$state/current.json"
      rtk proxy jq '{latest,ready,image,clientIp}' "$state/current.json"
      return 0
    fi
    rtk proxy sleep 5
  done
  echo 'Revision is not ready. Inspect Azure before retrying or rolling back.' >&2
  return 1
}

foshol_update() {
  local target previous suffix ip
  local -a change=()
  target=$(<"$state/target")
  foshol_check_image "$target"
  [[ ! -e "$state/before.json" ]]
  foshol_snapshot >"$state/preflight.json"
  rtk proxy jq -e '.latest==.ready and .ready!=null and .proxy=="" and
    (.clientIp==null or .clientIp=="false" or .clientIp=="true")' "$state/preflight.json"
  previous=$(rtk proxy jq -er .image "$state/preflight.json")
  [[ $previous != "$target" ]]
  foshol_check_image "$previous"
  ip=$(rtk proxy jq -c .clientIp "$state/preflight.json")
  if [[ ${FOSHOL_ENABLE_AZURE_CLIENT_IP:-false} == true ]]; then
    ip='"true"'
    change=(--set-env-vars AZURE_INGRESS_CLIENT_IP=true)
  fi
  suffix="final-$(rtk proxy date -u +%Y%m%d%H%M%S)"
  printf '%s\n' "$app--$suffix" >"$state/revision"
  printf '%s\n' "$ip" >"$state/ip.json"
  rtk proxy mv "$state/preflight.json" "$state/before.json"
  rtk proxy jq '{latest,ready,image,clientIp}' "$state/before.json"
  rtk proxy az containerapp update "${azure[@]}" --image "$target" --revision-suffix "$suffix" "${change[@]}" -o none
  foshol_wait "$target" "$app--$suffix" "$ip"
}

foshol_rollback() {
  local previous suffix ip
  local -a restore=()
  previous=$(rtk proxy jq -er .image "$state/before.json")
  foshol_check_image "$previous"
  foshol_snapshot >"$state/current.json"
  # Avoid overwriting a later deployment by another operator.
  rtk proxy jq -e --slurpfile before "$state/before.json" --arg rev "$(<"$state/revision")" \
    --arg target "$(<"$state/target")" '.id==$before[0].id and .latest==$rev and .image==$target' "$state/current.json"
  ip=$(rtk proxy jq -c .clientIp "$state/before.json")
  if [[ $ip != "$(<"$state/ip.json")" ]]; then
    if [[ $ip == null ]]; then
      restore=(--remove-env-vars AZURE_INGRESS_CLIENT_IP)
    else
      restore=(--set-env-vars "AZURE_INGRESS_CLIENT_IP=$(rtk proxy jq -r .clientIp "$state/before.json")")
    fi
  fi
  suffix="rollback-$(rtk proxy date -u +%Y%m%d%H%M%S)"
  rtk proxy az containerapp update "${azure[@]}" --image "$previous" --revision-suffix "$suffix" "${restore[@]}" -o none
  foshol_wait "$previous" "$app--$suffix" "$ip"
  foshol_ready "https://$host"
  rtk proxy curl -fsS --max-time 30 "https://$host/healthz" | rtk proxy jq -e '.status=="ok"'
}

case "$stage" in
  build) foshol_build ;;
  smoke) foshol_smoke ;;
  push) foshol_push ;;
  verify-digest) foshol_verify_digest ;;
  update) foshol_update ;;
  verify-live)
    foshol_wait "$(<"$state/target")" "$(<"$state/revision")" "$(<"$state/ip.json")"
    foshol_check "https://$host" true ;;
  rollback) foshol_rollback ;;
  *) echo "Usage: bash deploy/release.sh {build|smoke|push|verify-digest|update|verify-live|rollback}" >&2; exit 2 ;;
esac
