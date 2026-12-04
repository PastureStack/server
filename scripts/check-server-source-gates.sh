#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo_root"

failure_count=0
passed_gates=()

run_gate() {
  local name=$1
  shift

  printf 'SERVER_SOURCE_GATE_START gate=%s\n' "$name"
  if "$@"; then
    printf 'SERVER_SOURCE_GATE_PASS gate=%s\n' "$name"
    passed_gates+=("$name")
    return 0
  fi

  printf 'SERVER_SOURCE_GATE_FAIL gate=%s\n' "$name" >&2
  failure_count=$((failure_count + 1))
}

run_gate version_defaults scripts/check-server-ui-artifact-version.sh
run_gate bundled_catalog_source python3 scripts/package-catalog-source.py --verify
run_gate bundled_catalog_source_fixtures python3 scripts/test-bundled-catalog-source.py
run_gate catalog_exact_readiness python3 scripts/test-default-catalog-readiness.py
run_gate catalog_first_party_localization scripts/check-server-catalog-first-party-localization-patch.sh
run_gate catalog_card_brand scripts/check-server-catalog-card-brand-patch.sh
run_gate dockerfile_artifact_downloads scripts/check-server-dockerfile-artifact-downloads.sh
run_gate production_build_context python3 scripts/test-server-build-context.py
run_gate offline_ubuntu_security_updates python3 scripts/test-offline-ubuntu-security-updates.py
run_gate signed_security_mirror_recovery python3 scripts/test-signed-security-mirror-recovery.py
run_gate pcre2_official_backports python3 server/security/ubuntu-backports/test_pcre2_backport.py
run_gate pcre2_runtime_verifier python3 scripts/test-pcre2-runtime-verifier.py
run_gate engine_archive_contract python3 scripts/test-engine-archive-contract.py
run_gate engine_docker_defaults python3 scripts/test-engine-docker-defaults.py
run_gate lb_default_readback python3 scripts/test-default-lb-readback.py
run_gate runtime_contract_readback python3 scripts/test-runtime-contract-readback.py
run_gate server_dev_dockerfile_downloads scripts/check-server-dev-dockerfile-downloads.sh
run_gate install_cattle_binaries_downloads scripts/check-server-install-cattle-binaries-downloads.sh
run_gate build_artifact_downloads scripts/check-server-build-artifact-downloads.sh
run_gate cattle_sh_downloads scripts/check-server-cattle-sh-downloads.sh
run_gate cattle_sh_linked_env scripts/check-server-cattle-sh-linked-env.sh
run_gate performance_environment bash scripts/check-server-performance-env.sh
run_gate client_download_urls scripts/check-server-client-download-urls.sh
run_gate metric_mapper scripts/check-server-metric-mapper.sh
run_gate entry_advertise_address scripts/check-server-entry-advertise-address.sh
run_gate websocket_proxy_wrapper scripts/check-server-websocket-proxy-wrapper.sh
run_gate bootstrap_read_env scripts/check-server-bootstrap-read-env.sh
run_gate bootstrap_downloads scripts/check-server-bootstrap-downloads.sh
run_gate agent_base_downloads scripts/check-agent-base-downloads.sh
run_gate agent_run_downloads scripts/check-agent-run-downloads.sh
run_gate agent_run_env_parsing scripts/check-agent-run-env-parsing.sh
run_gate agent_control_plane_url python3 scripts/check-agent-control-plane-url.py
run_gate scripts_test_env scripts/check-scripts-test-env.sh
run_gate host_compat_inventory scripts/check-legacy-host-compat-inventory.sh
run_gate externaldb_restored_smoke scripts/check-externaldb-restored-server-smoke.sh
run_gate db_sanity_check scripts/check-database-sanity-check.sh
run_gate local_auth_rollback scripts/check-enable-local-auth-with-rollback.sh
run_gate migration_local_http scripts/check-migration-local-http.sh
run_gate approved_runtime_coordinate_migration scripts/check-migrate-approved-runtime-coordinates.sh
run_gate runtime_image_references scripts/check-server-runtime-image-references.sh
run_gate pack200_free scripts/check-server-pack200-free.sh
run_gate strong_artifact_hash scripts/check-server-strong-artifact-hash.sh
run_gate release_asset_integrity scripts/check-server-release-asset-integrity.sh
run_gate graphite_exporter_artifact scripts/check-server-graphite-exporter-artifact.sh
run_gate s6_overlay_artifact scripts/check-server-s6-overlay-artifact.sh
run_gate runtime_license_bundle scripts/check-server-runtime-license-bundle.sh
run_gate compose_executor_artifact scripts/check-server-compose-executor-artifact.sh
run_gate compose_release_identity python3 server/security/test_compose_release_identity.py
run_gate host_provisioner_artifact scripts/check-server-host-provisioner-artifact.sh
run_gate machine_driver_bundle_artifact scripts/check-server-machine-driver-bundle-artifact.sh
run_gate vsphere_cli_bundle_artifact scripts/check-server-vsphere-cli-bundle-artifact.sh
run_gate secret_delivery_api_artifact scripts/check-server-secret-delivery-api-artifact.sh
run_gate usage_telemetry_agent_artifact scripts/check-server-usage-telemetry-agent-artifact.sh
run_gate webhook_automation_service_artifact scripts/check-server-webhook-automation-service-artifact.sh
run_gate per_host_subnet_artifact scripts/check-server-per-host-subnet-artifact.sh
run_gate windows_node_agent_artifact scripts/check-server-windows-node-agent-artifact.sh
run_gate nested_agent_binary_qualification python3 scripts/test-server-nested-agent-scan.py
run_gate component_candidate_contract python3 scripts/test-server-component-candidate.py
run_gate official_asset_api_transport python3 scripts/test-server-component-native-api.py
run_gate server_jdk25_source_policy bash scripts/check-server-jdk25-source-policy.sh
run_gate server_jdk25_source_policy_fixtures bash scripts/check-server-jdk25-source-policy-fixtures.sh
run_gate cattle_artifact_mirror scripts/check-server-cattle-artifact-mirror.sh
run_gate console_workspace_patch scripts/check-server-console-workspace-patch.sh
run_gate docker_host_support_patch scripts/check-server-docker-host-support-patch.sh
run_gate container_metrics_ui_patch scripts/check-server-container-metrics-ui-patch.sh
run_gate storage_bulk_remove_ui_patch scripts/check-server-storage-bulk-remove-ui-patch.sh
run_gate openid_connect_patch scripts/check-server-openid-connect-patch.sh
run_gate oidc_api_host_patch scripts/check-server-oidc-api-host-patch.sh
run_gate oidc_recovery_patch scripts/check-server-oidc-recovery-patch.sh
run_gate identity_security_patch scripts/check-server-identity-security-patch.sh
run_gate mfa_self_service_patch scripts/check-server-mfa-self-service-patch.sh
run_gate api_explorer_patch scripts/check-server-api-explorer-patch.sh
run_gate api_explorer_integration python3 scripts/test-server-api-explorer-integration.py
run_gate port_preflight_runtime_patch scripts/check-server-port-preflight-runtime-patch.sh

printf 'failure_count=%s\n' "$failure_count"
if [ "$failure_count" -ne 0 ]; then
  exit 1
fi

passed_gate_list=$(IFS=,; printf '%s' "${passed_gates[*]}")
printf 'SERVER_SOURCE_GATES_OK gate_count=%s gates=%s manual_release_gates=jdk25_java_patches,cattle_jdk25_release_evidence\n' \
  "${#passed_gates[@]}" "$passed_gate_list"
