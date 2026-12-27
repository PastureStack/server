"""Focused source-only checks; no full gate, build, registry or runtime execution."""
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest


REPO = pathlib.Path(__file__).resolve().parents[1]
GATE = (REPO / 'scripts/check-server-api-explorer-patch.sh').read_text(encoding='utf-8')
DOCKER = 'server/Dockerfile.web-compose-release'
BUILD = 'server/build-api-explorer-patch-image.sh'
ENGINE_ARCHIVE = 'server/artifacts/verify-engine-archive.sh'
VEX = 'server/security/openvex.json'
VENDOR = 'server/security/vendor-pending.json'
COMPATIBILITY = 'COMPATIBILITY.md'
COMPOSE = 'server/artifacts/compose/docker-compose.yml'
IMAGE_REFERENCES = 'scripts/check-server-runtime-image-references.sh'
FILES = {name: (REPO / name).read_text(encoding='utf-8') for name in (DOCKER, BUILD, ENGINE_ARCHIVE, VEX, VENDOR, COMPATIBILITY, COMPOSE, IMAGE_REFERENCES)}
LB_IMAGE = 'ghcr.io/pasturestack/load-balancer-service:v0.9.38'
LB_DEFAULT_MARKERS = [
    'ENV DEFAULT_CATTLE_LB_INSTANCE_IMAGE=' + LB_IMAGE,
    'ENV DEFAULT_CATTLE_LB_INSTANCE_IMAGE_UUID=docker:' + LB_IMAGE,
    'COPY artifacts/compose/ /usr/share/cattle/compose/',
    'ENV DEFAULT_CATTLE_LB_INSTANCE_IMAGE_UPGRADE=' + LB_IMAGE,
]
LB_RUNTIME_MARKERS = [
    'DEFAULT_CATTLE_LB_INSTANCE_IMAGE=' + LB_IMAGE,
    'DEFAULT_CATTLE_LB_INSTANCE_IMAGE_UUID=docker:' + LB_IMAGE,
    'test -z "${CATTLE_LB_INSTANCE_IMAGE:-}${CATTLE_LB_INSTANCE_IMAGE_UUID:-}${RC16_LB_INSTANCE_IMAGE:-}${RC16_LB_INSTANCE_IMAGE_UUID:-}"',
    'test "$DEFAULT_CATTLE_LB_INSTANCE_IMAGE" = ' + LB_IMAGE,
    'test "$DEFAULT_CATTLE_LB_INSTANCE_IMAGE_UUID" = docker:' + LB_IMAGE,
    'test "$(grep -Fxc "  image: ' + LB_IMAGE + '" /usr/share/cattle/compose/docker-compose.yml)" = 2',
    'test "$DEFAULT_CATTLE_LB_INSTANCE_IMAGE_UPGRADE" = ' + LB_IMAGE,
]
PUBLISHED_508 = 'Server `v1.6.508` 已正式發布，封裝 Web Console `1.6.171`。'
STALE_508_CANDIDATE = 'Server `v1.6.508` candidate packages Web Console `1.6.171`'
COMPATIBILITY_CODE = 'SERVER_CREATE_RESPONSE_ORDER_COMPATIBILITY_MISSING'
WEB_SHA = 'c49c3a8dcb5eda83d14f5aabc2d2ee2f97f0c24c885f08ff2b7c005e022c7cb0'
WEB_SOURCE = '0351220e7194aba0a5dfade5eea573e890d0a5e3'
WEB_SBOM_SHA = '51318596e78018df4082cc7162e6c88b38f21845ec1b52de2879d69d610ccf62'
WEB_LOCK_SHA = '6eb03b09dada719fe50c14d5eac78d244877b2cda83b3c167e93caa16323e976'
CATALOG_COMMIT = 'e7aa3a4f91be9b88f2d62ebdbdd89483b2bab8cb'
ENGINE_SHA = '4d78a5de239ed23397653b9c4f0326505be05b3afc0d2c7c918616ebc4f1a6e1'
ENGINE_SOURCE = '33a286c829693f0be99d5f3e1ad4fd9a1c308e1a'
OLD_COORDINATES = {
    'v1.6.619': 'v1.6.521',
    '1.6.255': '1.6.181',
    WEB_SHA: '9199681f2c4311f3fbe8727fcf0f6fa136c9bafe9fbe9d13878c55df442a7a03',
    WEB_SOURCE: '7f2bdad0c90a3241693c2ddd4475202ababba550',
    CATALOG_COMMIT: '7670ffd81d5f0b5570197fb03c7e55b46da45bf3',
}
# Current Engine and Web use the reviewed immutable component identities.
# Published521 component values remain mutation controls.
# Component coordinates do not establish Server artifact/runtime acceptance.
CATALOG_FIELDS = (
    ('VERSION', 'version', '0.20.21'),
    ('COMMIT', 'commit', 'a3ac73437e8260f25f0bb0bcf39d213eb5161c22'),
    ('ARCHIVE_SHA256', 'archive_sha256', 'dbc2a9a0dfc3ee5f44bd7b0abb7c61a8b921d128f97d1bf1507b53d66db2e798'),
    ('BINARY_SHA256', 'binary_sha256', '10200ff3e3cc8f9bbe12d35c423f2dab00da224b0b17301799279bfa050b02c7'),
    ('SQLITE_BINARY_SHA256', 'sqlite_binary_sha256', 'f6248612a57afb067e5458a23c51a6b38d7dca589c93811051ec37558061036d'),
    ('LICENSE_SHA256', 'license_sha256', '0d542e0c8804e39aa7f37eb00da5a762149dc682d7829451287e11b938e94594'),
)
LEGACY_ENGINE_COORDINATES = {
    '0.183.402': '0.183.337',
    ENGINE_SHA: '7e45189f2b57097efc7929c04ddf7767aebbe027d1b9f90023aa6711522c5c80',
    ENGINE_SOURCE: 'ba041fe312dfe97fc1e5144af576ddcf1b573d8e',
}
EXPECTED = {
    COMPATIBILITY_CODE: (COMPATIBILITY, PUBLISHED_508),
    'SERVER_INCREMENTAL_RELEASE_DEFAULT_MISSING': (DOCKER, 'ARG SERVER_RELEASE_TAG=v1.6.619'),
    'SERVER_INCREMENTAL_RELEASE_VERSION_MISSING': (DOCKER, 'org.opencontainers.image.version="${SERVER_RELEASE_TAG}"'),
    'SERVER_INCREMENTAL_RELEASE_RUNTIME_VERSION_MISSING': (DOCKER, 'ENV CATTLE_RANCHER_SERVER_VERSION=${SERVER_RELEASE_TAG}'),
    'SERVER_INCREMENTAL_WEB_CONSOLE_VERSION_MISSING': (DOCKER, 'ARG WEB_CONSOLE_RELEASE_TAG=1.6.255'),
    'SERVER_INCREMENTAL_WEB_CONSOLE_ARTIFACT_MISSING': (DOCKER, 'ARG WEB_CONSOLE_ARTIFACT=web-console-1.6.255.tar.gz'),
    'SERVER_INCREMENTAL_WEB_CONSOLE_HASH_MISSING': (DOCKER, 'ARG WEB_CONSOLE_ARTIFACT_SHA256=' + WEB_SHA),
    'SERVER_INCREMENTAL_WEB_CONSOLE_COMMIT_MISSING': (DOCKER, 'ARG WEB_CONSOLE_COMMIT=' + WEB_SOURCE),
    'SERVER_INCREMENTAL_WEB_CONSOLE_LOCK_HASH_MISSING': (DOCKER, 'ARG WEB_CONSOLE_LOCK_SHA256=' + WEB_LOCK_SHA),
    'SERVER_INCREMENTAL_WEB_CONSOLE_SBOM_HASH_MISSING': (DOCKER, 'ARG WEB_CONSOLE_RUNTIME_SBOM_SHA256=' + WEB_SBOM_SHA),
    'SERVER_INCREMENTAL_WEB_CONSOLE_BUILD_COMMIT_MISSING': (BUILD, 'web_console_commit=${WEB_CONSOLE_COMMIT:-' + WEB_SOURCE + '}'),
    'SERVER_INCREMENTAL_WEB_CONSOLE_BUILD_VERSION_MISSING': (BUILD, 'web_console_release_tag=${WEB_CONSOLE_RELEASE_TAG:-1.6.255}'),
    'SERVER_INCREMENTAL_WEB_CONSOLE_BUILD_ARTIFACT_MISSING': (BUILD, 'web_console_artifact=${WEB_CONSOLE_ARTIFACT:-web-console-1.6.255.tar.gz}'),
    'SERVER_INCREMENTAL_WEB_CONSOLE_BUILD_HASH_MISSING': (BUILD, 'web_console_artifact_sha256=${WEB_CONSOLE_ARTIFACT_SHA256:-' + WEB_SHA + '}'),
    'SERVER_INCREMENTAL_WEB_CONSOLE_BUILD_LOCK_HASH_MISSING': (BUILD, 'web_console_lock_sha256=${WEB_CONSOLE_LOCK_SHA256:-' + WEB_LOCK_SHA + '}'),
    'SERVER_INCREMENTAL_WEB_CONSOLE_BUILD_SBOM_HASH_MISSING': (BUILD, 'web_console_runtime_sbom_sha256=${WEB_CONSOLE_RUNTIME_SBOM_SHA256:-' + WEB_SBOM_SHA + '}'),
    'SERVER_INCREMENTAL_RELEASE_BUILD_VERSION_MISSING': (BUILD, 'image=${IMAGE:-pasturestack-validation/server:v1.6.619}'),
    'SERVER_INCREMENTAL_RELEASE_BUILD_DEFAULT_MISSING': (BUILD, 'server_release_tag=${SERVER_RELEASE_TAG:-v1.6.619}'),
    'SERVER_INCREMENTAL_RELEASE_BUILD_RUNTIME_VERSION_MISSING': (BUILD, 'CATTLE_RANCHER_SERVER_VERSION="${server_release_tag}"'),
    'SERVER_WEB_CONSOLE_RUNTIME_VERSION_GATE_MISSING': (BUILD, 'test "$(cat "${web_root}/VERSION.txt")" = "${WEB_CONSOLE_RELEASE_TAG}"'),
    'SERVER_VOLUME_NATIVE_READ_ONLY_BUILD_GATE_MISSING': (DOCKER, 'grep -F \'"volume.isNative" : "r"\' >/dev/null'),
    'SERVER_VOLUME_NATIVE_READ_ONLY_RUNTIME_GATE_MISSING': (BUILD, r'grep -F "\"volume.isNative\" : \"r\"" >/dev/null'),
    'SERVER_WEB_CREATE_IDENTITY_BUILD_GATE_MISSING': (DOCKER, "grep -aF 'createIdentity' \"${web_root}\"/assets/*.js >/dev/null"),
    'SERVER_WEB_CANONICAL_RECORD_BUILD_GATE_MISSING': (DOCKER, "grep -aF 'hasRecord' \"${web_root}\"/assets/*.js >/dev/null"),
    'SERVER_WEB_CREATE_IDENTITY_RUNTIME_GATE_MISSING': (BUILD, "grep -aF \"createIdentity\" \"${web_root}\"/assets/*.js >/dev/null"),
    'SERVER_WEB_CANONICAL_RECORD_RUNTIME_GATE_MISSING': (BUILD, "grep -aF \"hasRecord\" \"${web_root}\"/assets/*.js >/dev/null"),
    'SERVER_CATALOG_VERSION_LABEL_COMMIT_MISSING': (DOCKER, 'ENV PASTURESTACK_CATALOG_COMMIT=' + CATALOG_COMMIT),
    'SERVER_CATALOG_VERSION_LABEL_URL_MISSING': (DOCKER, '\"pinnedCommit\":\"' + CATALOG_COMMIT + '\"'),
    'SERVER_CATALOG_VERSION_LABEL_IMAGE_GATE_MISSING': (BUILD, 'PASTURESTACK_CATALOG_COMMIT=' + CATALOG_COMMIT),
}
for _upper, _lower, _value in CATALOG_FIELDS:
    EXPECTED['SERVER_INCREMENTAL_CATALOG_' + _upper + '_MISSING'] = (
        DOCKER, 'ARG CATALOG_SERVICE_' + _upper + '=' + _value)
    EXPECTED['SERVER_INCREMENTAL_CATALOG_BUILD_' + _upper + '_MISSING'] = (
        BUILD, 'catalog_service_' + _lower + '=${CATALOG_SERVICE_' + _upper + ':-' + _value + '}')
CREATE_RESPONSE_CODES = ['SERVER_WEB_CREATE_IDENTITY_BUILD_GATE_MISSING','SERVER_WEB_CANONICAL_RECORD_BUILD_GATE_MISSING','SERVER_WEB_CREATE_IDENTITY_RUNTIME_GATE_MISSING','SERVER_WEB_CANONICAL_RECORD_RUNTIME_GATE_MISSING']
ENGINE_EXPECTED = {
    'SERVER_INCREMENTAL_ENGINE_REPLACEMENT_MISSING': (DOCKER, 'release_engine_marker', (
        'ARG ORCHESTRATION_ENGINE_RELEASE_TAG=v0.183.402',
        'ARG ORCHESTRATION_ENGINE_ARTIFACT=cattle.jar',
        'ARG ORCHESTRATION_ENGINE_ARTIFACT_SHA256=' + ENGINE_SHA,
        'ARG ORCHESTRATION_ENGINE_COMMIT=' + ENGINE_SOURCE,
        'ARG ORCHESTRATION_ENGINE_VERSION=0.183.402',
        'sh /usr/share/cattle/verify-engine-archive.sh "${archive}" "${ORCHESTRATION_ENGINE_VERSION}" "${ORCHESTRATION_ENGINE_ARTIFACT_SHA256}"',
        'cattle-resources-${ORCHESTRATION_ENGINE_VERSION}.jar',
        'cattle-app-config-${ORCHESTRATION_ENGINE_VERSION}.jar',
        'ENV CATTLE_CATTLE_VERSION=${ORCHESTRATION_ENGINE_RELEASE_TAG}',
    )),
    'SERVER_INCREMENTAL_ENGINE_BUILD_COORDINATE_MISSING': (BUILD, 'release_engine_build_marker', (
        'orchestration_engine_release_tag=${ORCHESTRATION_ENGINE_RELEASE_TAG:-v0.183.402}',
        'orchestration_engine_artifact=${ORCHESTRATION_ENGINE_ARTIFACT:-cattle.jar}',
        'orchestration_engine_artifact_sha256=${ORCHESTRATION_ENGINE_ARTIFACT_SHA256:-' + ENGINE_SHA + '}',
        'orchestration_engine_commit=${ORCHESTRATION_ENGINE_COMMIT:-' + ENGINE_SOURCE + '}',
        'CATTLE_CATTLE_VERSION="${orchestration_engine_release_tag}"',
        'cattle-resources-${ORCHESTRATION_ENGINE_VERSION}.jar',
        '< "${server_dir}/artifacts/verify-engine-archive.sh"',
    )),
    'SERVER_INCREMENTAL_ENGINE_ARCHIVE_CONTRACT_MISSING': (ENGINE_ARCHIVE, 'engine_archive_marker', (
        'grep -Fx "Implementation-Version: $expected_version"',
        'WEB-INF/lib/freemarker-2.3.35.jar',
        'WEB-INF/lib/hazelcast-5.7.7.jar',
        'WEB-INF/lib/guava-33.7.2-jre.jar',
        'b530942257fb935f8b2cfaa5f8eb5bd59c555fd8e8d01b8ce98912e077ea606c',
        'a72ddfd7638527cbccd79d9d3e3611e2979cadd78e615381f230c07a2767b631',
        'Rejected old Freemarker dependency',
        'Rejected old Hazelcast dependency',
        'Duplicate Orchestration Engine JAR path',
        'Unsafe Orchestration Engine JAR path',
    )),
}


INCREMENTAL_CONTRACTS = [
    [
        "incremental_producer_marker",
        "server/Dockerfile.web-compose-release",
        [
            "ARG HOST_PROVISIONER_VERSION=0.39.14",
            "ARG HOST_PROVISIONER_COMMIT=2e2bc040b02df5b0d04f5361eba431ff7466d853",
            "ARG HOST_PROVISIONER_ARCHIVE_SHA256=aae212c6c5dcffc9032e21721deedcba1b12c47b41c4a044dd7189279f292cfe",
            "ARG HOST_PROVISIONER_BINARY_SHA256=6debb6989351e32747fd02fcf71813dc08c670b991b045e4682479714685dd9e",
            "ARG SECRET_DELIVERY_API_VERSION=0.3.6",
            "ARG SECRET_DELIVERY_API_COMMIT=43686c681f9e7b5403b01330ba132d88c58fa0c4",
            "ARG SECRET_DELIVERY_API_ARCHIVE_SHA256=f3373abaad74c1c59bee854120fef7f7d9c7f29e26763f836cbd19942897ab08",
            "ARG SECRET_DELIVERY_API_BINARY_SHA256=e589fc90ec66868a2b53cd71c8d031ab52e0c5e705e33d6e7135d96b790afffb",
            "ARG USAGE_TELEMETRY_AGENT_VERSION=0.4.6",
            "ARG USAGE_TELEMETRY_AGENT_COMMIT=b9f97a20283c57f59c3fdbd51c7020ab8d08159a",
            "ARG USAGE_TELEMETRY_AGENT_ARCHIVE_SHA256=920d9e4f58c663d0bbb64cf87e44e254b4b36b29003bc5eb50255b9a17383f74",
            "ARG USAGE_TELEMETRY_AGENT_BINARY_SHA256=5782b753e4dc7fccc7a3df9faa68535297a453970a128a66d3846d3d0bd6fa6b",
            "ARG COMPOSE_EXECUTOR_COMMIT=1ebc884c674b13ac44c94ebeadd7f2d59c2b7383",
            "ARG COMPOSE_EXECUTOR_ARCHIVE_SHA256=e9816db1e209ecf125756436d6c56db9728598c6eed8f6e42958821e6a03862f"
        ]
    ],
    [
        "incremental_producer_build_marker",
        "server/build-api-explorer-patch-image.sh",
        [
            "host_provisioner_version=${HOST_PROVISIONER_VERSION:-0.39.14}",
            "host_provisioner_commit=${HOST_PROVISIONER_COMMIT:-2e2bc040b02df5b0d04f5361eba431ff7466d853}",
            "host_provisioner_archive_sha256=${HOST_PROVISIONER_ARCHIVE_SHA256:-aae212c6c5dcffc9032e21721deedcba1b12c47b41c4a044dd7189279f292cfe}",
            "host_provisioner_binary_sha256=${HOST_PROVISIONER_BINARY_SHA256:-6debb6989351e32747fd02fcf71813dc08c670b991b045e4682479714685dd9e}",
            "secret_delivery_api_version=${SECRET_DELIVERY_API_VERSION:-0.3.6}",
            "secret_delivery_api_commit=${SECRET_DELIVERY_API_COMMIT:-43686c681f9e7b5403b01330ba132d88c58fa0c4}",
            "secret_delivery_api_archive_sha256=${SECRET_DELIVERY_API_ARCHIVE_SHA256:-f3373abaad74c1c59bee854120fef7f7d9c7f29e26763f836cbd19942897ab08}",
            "secret_delivery_api_binary_sha256=${SECRET_DELIVERY_API_BINARY_SHA256:-e589fc90ec66868a2b53cd71c8d031ab52e0c5e705e33d6e7135d96b790afffb}",
            "usage_telemetry_agent_version=${USAGE_TELEMETRY_AGENT_VERSION:-0.4.6}",
            "usage_telemetry_agent_commit=${USAGE_TELEMETRY_AGENT_COMMIT:-b9f97a20283c57f59c3fdbd51c7020ab8d08159a}",
            "usage_telemetry_agent_archive_sha256=${USAGE_TELEMETRY_AGENT_ARCHIVE_SHA256:-920d9e4f58c663d0bbb64cf87e44e254b4b36b29003bc5eb50255b9a17383f74}",
            "usage_telemetry_agent_binary_sha256=${USAGE_TELEMETRY_AGENT_BINARY_SHA256:-5782b753e4dc7fccc7a3df9faa68535297a453970a128a66d3846d3d0bd6fa6b}",
            "compose_executor_version=${COMPOSE_EXECUTOR_VERSION:-0.14.48}",
            "compose_executor_commit=${COMPOSE_EXECUTOR_COMMIT:-1ebc884c674b13ac44c94ebeadd7f2d59c2b7383}",
            "compose_executor_archive_sha256=${COMPOSE_EXECUTOR_ARCHIVE_SHA256:-e9816db1e209ecf125756436d6c56db9728598c6eed8f6e42958821e6a03862f}",
            "compose_executor_binary_sha256=${COMPOSE_EXECUTOR_BINARY_SHA256:-fd201fc77275dd64bffcb41a7ce2c71c337eb38a21c2ddd3b86a052a6b3ac971}"
        ]
    ],
    [
        "incremental_producer_runtime_marker",
        "server/Dockerfile.web-compose-release",
        [
            "COPY --chmod=0755 artifacts/verify-runtime-producer.sh /usr/local/bin/verify-runtime-producer",
            "verify-runtime-producer \"$component\" \"$version\" \"$commit\" \"/tmp/${artifact}\" \"$binary_sha\" \"/out/$component\";",
            "install -m 0755 /out/host-provisioner/host-provisioner /out/runtime-bin/host-provisioner.real;",
            "cp -a /out/host-provisioner-licenses /out/runtime-licenses/host-provisioner;",
            "install -m 0755 /out/secret-delivery-api/secret-delivery-api /out/runtime-bin/secret-delivery-api;",
            "cp -a /out/secret-delivery-api-licenses /out/runtime-licenses/secret-delivery-api;",
            "install -m 0755 /out/usage-telemetry-agent/usage-telemetry-agent /out/runtime-bin/usage-telemetry-agent;",
            "cp -a /out/usage-telemetry-agent-licenses /out/runtime-licenses/usage-telemetry-agent;",
            "echo \"${HOST_PROVISIONER_BINARY_SHA256}  /usr/bin/host-provisioner.real\" | sha256sum -c -;",
            "/usr/bin/host-provisioner.real -v | grep -F \"${HOST_PROVISIONER_VERSION}\" >/dev/null;",
            "test -s /usr/share/licenses/pasturestack/host-provisioner/LICENSE;",
            "test -s /usr/share/licenses/pasturestack/host-provisioner/ORIGIN.md;",
            "test \"$(find /usr/share/licenses/pasturestack/host-provisioner/licenses -type f | wc -l)\" -eq 36;",
            "echo \"${SECRET_DELIVERY_API_BINARY_SHA256}  /usr/bin/secret-delivery-api\" | sha256sum -c -;",
            "/usr/bin/secret-delivery-api --version | grep -F \"v${SECRET_DELIVERY_API_VERSION}\" >/dev/null;",
            "test \"$(readlink -f /usr/bin/secrets-api)\" = /usr/bin/secret-delivery-api;",
            "echo \"${USAGE_TELEMETRY_AGENT_BINARY_SHA256}  /usr/bin/usage-telemetry-agent\" | sha256sum -c -;",
            "/usr/bin/usage-telemetry-agent --version | grep -F \"usage-telemetry-agent ${USAGE_TELEMETRY_AGENT_VERSION} (\" >/dev/null;",
            "test \"$(readlink -f /usr/bin/telemetry)\" = /usr/bin/usage-telemetry-agent;",
            "test ! -e \"${license_dir}/${component}\";",
            "grep -Fx 'Go compiler: 1.27.5' \"${license_dir}/SERVER-PRODUCER-SOURCES.txt\" >/dev/null;",
            "test -s \"${license_dir}/${component}-${suffix}\";",
            "test -s /usr/share/licenses/pasturestack/usage-telemetry-agent/usage-telemetry-agent-PRIVACY.md;"
        ]
    ],
    [
        "incremental_go_marker",
        "server/Dockerfile.web-compose-release",
        [
            "ARG ARTIFACT_HELPER_IMAGE=golang:1.27.5-bookworm@sha256:d545147393d9f53226bb60624f0f53a6173493c9d3eb456ec800e15b9152036e",
            "test \"$(go version | awk '{print $3}')\" = go1.27.5;",
            "test \"$(go version -m /out/pasturestack-console-broker | awk 'NR==1 {print $2}')\" = go1.27.5;",
            "ENV PASTURESTACK_RUNTIME_GO_VERSION=1.27.5",
            "ENV PASTURESTACK_CONSOLE_BROKER_GO_VERSION=1.27.5",
            "ARG ENGINE_READONLY_SCHEMA_SHA256=7f274219e8dd9c6d750a408a6edec1448b564f4b16ba2204c425c5b45cec2233",
            "ARG ENGINE_RESTRICTED_SCHEMA_SHA256=f854ba99260f29e324ab7446a8592996946038920ac9bcf17689d98d1ebc5e51"
        ]
    ],
    [
        "incremental_go_build_marker",
        "server/build-api-explorer-patch-image.sh",
        [
            "PASTURESTACK_RUNTIME_GO_VERSION=1.27.5",
            "PASTURESTACK_CONSOLE_BROKER_GO_VERSION=1.27.5",
            "test -x /usr/bin/pasturestack-console-broker",
            "grep -aF \"go1.27.5\" /usr/bin/pasturestack-console-broker >/dev/null",
            "console_broker_go=1.27.5",
            "grep -aF \"go1.27.5\" \"${binary}\" >/dev/null",
            "runtime_go=1.27.5",
            "engine_readonly_schema_sha256=${ENGINE_READONLY_SCHEMA_SHA256:-7f274219e8dd9c6d750a408a6edec1448b564f4b16ba2204c425c5b45cec2233}",
            "engine_restricted_schema_sha256=${ENGINE_RESTRICTED_SCHEMA_SHA256:-f854ba99260f29e324ab7446a8592996946038920ac9bcf17689d98d1ebc5e51}"
        ]
    ],
    [
        "incremental_input_marker",
        "server/build-api-explorer-patch-image.sh",
        [
            "\"$orchestration_engine_artifact|$orchestration_engine_artifact_sha256\"",
            "\"$web_console_artifact|$web_console_artifact_sha256\"",
            "\"$web_console_runtime_sbom_artifact|$web_console_runtime_sbom_sha256\"",
            "\"websocket-proxy-${websocket_proxy_version}-linux-amd64.tar.xz|$websocket_proxy_archive_sha256\"",
            "\"host-api-${host_api_version}.tar.gz|$host_api_archive_sha256\"",
            "\"node-agent-${node_agent_version}.tar.gz|$node_agent_archive_sha256\"",
            "\"per-host-subnet-${per_host_subnet_version}-windows-amd64.zip|$per_host_subnet_archive_sha256\"",
            "\"host-provisioner-${host_provisioner_version}-linux-amd64.tar.xz|$host_provisioner_archive_sha256\"",
            "\"secret-delivery-api-${secret_delivery_api_version}-linux-amd64.tar.xz|$secret_delivery_api_archive_sha256\"",
            "\"usage-telemetry-agent-${usage_telemetry_agent_version}-linux-amd64.tar.xz|$usage_telemetry_agent_archive_sha256\"",
            "\"catalog-service-${catalog_service_version}.tar.xz|$catalog_service_archive_sha256\"",
            "\"catalog-service-${catalog_service_version}-LICENSE.txt|$catalog_service_license_sha256\"",
            "\"authentication-service-${authentication_service_version}-linux-amd64.tar.xz|$authentication_service_archive_sha256\"",
            "\"webhook-automation-service-${webhook_automation_service_version}-linux-amd64.tar.xz|$webhook_automation_service_archive_sha256\"",
            "\"compose-executor-${compose_executor_version}-linux-amd64.gz|$compose_executor_archive_sha256\"",
            "\"vsphere-cli-bundle-${vsphere_cli_bundle_version}-linux-amd64.tar.xz|$vsphere_cli_bundle_archive_sha256\"",
            "[[ \"$actual_components\" == \"$expected_components\" ]]",
            "printf '%s  %s\\n' \"$component_sha256\" \"$component_directory/$component_name\" | sha256sum -c -"
        ]
    ]
]
INCREMENTAL_CONTRACTS += [
    ('api_explorer_release_marker', DOCKER, [
        'ARG API_EXPLORER_RELEASE_TAG=v1.1.22',
        'ARG API_EXPLORER_ARTIFACT=api-explorer-1.1.22.tar.gz',
        'ARG API_EXPLORER_ARTIFACT_SHA256=31564c3409313b7f5ce95486f6445f099646957f7c984de3f045245884e5c5f0',
        'ARG API_EXPLORER_COMMIT=f84aad3e40f4a364aab42273e46767f756fb551f',
        'COPY --chmod=0755 artifacts/prepare-api-explorer.sh /usr/local/bin/prepare-api-explorer',
        'fetch-server-component "${COMPONENT_ARTIFACT_MODE}" "${API_EXPLORER_RELEASE_BASE_URL%/}/${API_EXPLORER_RELEASE_TAG}/${API_EXPLORER_ARTIFACT}" "${API_EXPLORER_ARTIFACT}" "${API_EXPLORER_ARTIFACT_SHA256}" /tmp/api-explorer.tar.gz;',
        'prepare-api-explorer /tmp/api-explorer.tar.gz 1.1.22 "${API_EXPLORER_COMMIT}" /out/api-explorer;',
        'COPY --from=release_artifacts /out/api-explorer/ /tmp/pasturestack-api-ui/',
        'COPY --from=release_artifacts /out/api-explorer.sha256 /tmp/pasturestack-api-ui.sha256',
        'mv /tmp/pasturestack-api-ui api-ui;',
        '(cd api-ui && sha256sum -c /tmp/pasturestack-api-ui.sha256);',
        'ENV CATTLE_API_UI_VERSION=1.1.22',
        'ENV PASTURESTACK_API_EXPLORER_PACKAGE=1.1.22',
        'ENV PASTURESTACK_API_EXPLORER_COMMIT=${API_EXPLORER_COMMIT}',
        'ENV PASTURESTACK_API_EXPLORER_ARTIFACT_SHA256=${API_EXPLORER_ARTIFACT_SHA256}',
    ]),
]
EXACT_COMPONENT_INPUTS = [
    "\"$orchestration_engine_artifact|$orchestration_engine_artifact_sha256\"",
    "\"$api_explorer_artifact|$api_explorer_artifact_sha256\"",
    "\"$web_console_artifact|$web_console_artifact_sha256\"",
    "\"$web_console_runtime_sbom_artifact|$web_console_runtime_sbom_sha256\"",
    "\"websocket-proxy-${websocket_proxy_version}-linux-amd64.tar.xz|$websocket_proxy_archive_sha256\"",
    "\"host-api-${host_api_version}.tar.gz|$host_api_archive_sha256\"",
    "\"node-agent-${node_agent_version}.tar.gz|$node_agent_archive_sha256\"",
    "\"node-agent-${node_agent_version}-windows-amd64.zip|$node_agent_windows_archive_sha256\"",
    "\"per-host-subnet-${per_host_subnet_version}-windows-amd64.zip|$per_host_subnet_archive_sha256\"",
    "\"host-provisioner-${host_provisioner_version}-linux-amd64.tar.xz|$host_provisioner_archive_sha256\"",
    "\"secret-delivery-api-${secret_delivery_api_version}-linux-amd64.tar.xz|$secret_delivery_api_archive_sha256\"",
    "\"usage-telemetry-agent-${usage_telemetry_agent_version}-linux-amd64.tar.xz|$usage_telemetry_agent_archive_sha256\"",
    "\"catalog-service-${catalog_service_version}.tar.xz|$catalog_service_archive_sha256\"",
    "\"catalog-service-${catalog_service_version}-LICENSE.txt|$catalog_service_license_sha256\"",
    "\"authentication-service-${authentication_service_version}-linux-amd64.tar.xz|$authentication_service_archive_sha256\"",
    "\"webhook-automation-service-${webhook_automation_service_version}-linux-amd64.tar.xz|$webhook_automation_service_archive_sha256\"",
    "\"compose-executor-${compose_executor_version}-linux-amd64.gz|$compose_executor_archive_sha256\"",
    "\"vsphere-cli-bundle-${vsphere_cli_bundle_version}-linux-amd64.tar.xz|$vsphere_cli_bundle_archive_sha256\"",
    "\"machine-driver-bundle-${machine_driver_bundle_version}-linux-amd64.tar.xz|$machine_driver_bundle_archive_sha256\""
]


RUNTIME_BINARIES = [
    [
        "/out/catalog-service/catalog-service",
        "/out/runtime-bin/catalog-service.real"
    ],
    [
        "/out/catalog-service/catalog-service-sqlite",
        "/out/runtime-bin/catalog-service-sqlite"
    ],
    [
        "/out/authentication-service/authentication-service",
        "/out/runtime-bin/authentication-service.real"
    ],
    [
        "/out/websocket-proxy/websocket-proxy",
        "/out/runtime-bin/websocket-proxy.real"
    ],
    [
        "/out/webhook-automation-service/webhook-automation-service",
        "/out/runtime-bin/webhook-automation-service"
    ],
    [
        "/out/compose-executor",
        "/out/runtime-bin/compose-executor.real"
    ],
    [
        "/out/vsphere-cli-bundle/govc",
        "/out/runtime-bin/govc"
    ],
    [
        "/out/host-provisioner/host-provisioner",
        "/out/runtime-bin/host-provisioner.real"
    ],
    [
        "/out/secret-delivery-api/secret-delivery-api",
        "/out/runtime-bin/secret-delivery-api"
    ],
    [
        "/out/usage-telemetry-agent/usage-telemetry-agent",
        "/out/runtime-bin/usage-telemetry-agent"
    ],
    [
        "/out/machine-driver-bundle/docker-machine",
        "/out/runtime-bin/docker-machine"
    ],
    [
        "/out/machine-driver-bundle/docker-machine-driver-packet",
        "/out/runtime-bin/docker-machine-driver-packet"
    ]
]
RUNTIME_LEGAL = [
    [
        "/out/machine-driver-bundle/licenses",
        "/out/runtime-licenses/machine-driver-bundle"
    ],
    [
        "/out/catalog-service-licenses",
        "/out/runtime-licenses/catalog-service"
    ],
    [
        "/out/host-provisioner-licenses",
        "/out/runtime-licenses/host-provisioner"
    ],
    [
        "/out/secret-delivery-api-licenses",
        "/out/runtime-licenses/secret-delivery-api"
    ],
    [
        "/out/usage-telemetry-agent-licenses",
        "/out/runtime-licenses/usage-telemetry-agent"
    ],
    [
        "/out/webhook-automation-service/webhook-automation-service-COMPATIBILITY.md",
        "/out/webhook-automation-service/webhook-automation-service-LICENSES.txt",
        "/out/webhook-automation-service/webhook-automation-service-SOURCES.txt",
        "/out/webhook-automation-service/webhook-automation-service-THIRD-PARTY-NOTICES.md",
        "/out/runtime-licenses/webhook-automation-service/"
    ],
    [
        "/out/vsphere-cli-bundle/vsphere-cli-bundle-LICENSES.txt",
        "/out/vsphere-cli-bundle/vsphere-cli-bundle-SOURCES.txt",
        "/out/vsphere-cli-bundle/vsphere-cli-bundle-THIRD-PARTY-NOTICES.txt",
        "/out/runtime-licenses/vsphere-cli-bundle/"
    ]
]
RUNTIME_LAYOUT_MARKERS = [
    "install -m 0755 /out/catalog-service/catalog-service /out/runtime-bin/catalog-service.real;",
    "install -m 0755 /out/catalog-service/catalog-service-sqlite /out/runtime-bin/catalog-service-sqlite;",
    "install -m 0755 /out/authentication-service/authentication-service /out/runtime-bin/authentication-service.real;",
    "install -m 0755 /out/websocket-proxy/websocket-proxy /out/runtime-bin/websocket-proxy.real;",
    "install -m 0755 /out/webhook-automation-service/webhook-automation-service /out/runtime-bin/webhook-automation-service;",
    "install -m 0755 /out/compose-executor /out/runtime-bin/compose-executor.real;",
    "install -m 0755 /out/vsphere-cli-bundle/govc /out/runtime-bin/govc;",
    "install -m 0755 /out/host-provisioner/host-provisioner /out/runtime-bin/host-provisioner.real;",
    "install -m 0755 /out/secret-delivery-api/secret-delivery-api /out/runtime-bin/secret-delivery-api;",
    "install -m 0755 /out/usage-telemetry-agent/usage-telemetry-agent /out/runtime-bin/usage-telemetry-agent;",
    "cp -a /out/catalog-service-licenses /out/runtime-licenses/catalog-service;",
    "cp -a /out/host-provisioner-licenses /out/runtime-licenses/host-provisioner;",
    "cp -a /out/secret-delivery-api-licenses /out/runtime-licenses/secret-delivery-api;",
    "cp -a /out/usage-telemetry-agent-licenses /out/runtime-licenses/usage-telemetry-agent;",
    "/out/webhook-automation-service/webhook-automation-service-COMPATIBILITY.md",
    "/out/webhook-automation-service/webhook-automation-service-LICENSES.txt",
    "/out/webhook-automation-service/webhook-automation-service-SOURCES.txt",
    "/out/webhook-automation-service/webhook-automation-service-THIRD-PARTY-NOTICES.md",
    "/out/runtime-licenses/webhook-automation-service/",
    "/out/vsphere-cli-bundle/vsphere-cli-bundle-LICENSES.txt",
    "/out/vsphere-cli-bundle/vsphere-cli-bundle-SOURCES.txt",
    "/out/vsphere-cli-bundle/vsphere-cli-bundle-THIRD-PARTY-NOTICES.txt",
    "/out/runtime-licenses/vsphere-cli-bundle/",
    "COPY --from=release_artifacts --chmod=0755 /out/runtime-bin/ /usr/bin/",
    "COPY --from=release_artifacts /out/runtime-licenses/ /usr/share/licenses/pasturestack/",
    "test \"$(find /out/runtime-bin -mindepth 1 -maxdepth 1 -type f | wc -l)\" -eq 21;",
    "test \"$(find /out/runtime-licenses -mindepth 1 -maxdepth 1 -type d | wc -l)\" -eq 8;",
    "test -z \"$(find /out/runtime-bin /out/runtime-licenses -type l -print -quit)\""
]


def stale(marker):
    for coordinate, old in OLD_COORDINATES.items():
        marker = marker.replace(coordinate, old)
    return marker


def stale_engine(marker):
    for coordinate, old in LEGACY_ENGINE_COORDINATES.items():
        marker = marker.replace(coordinate, old)
    return marker


def engine_gate_markers(gate, variable):
    header = 'for ' + variable + ' in '
    normalized = gate.replace('\\\n', ' ')
    if normalized.count(header) != 1:
        raise AssertionError('CURRENT_ENGINE_GATE_SHAPE_MISMATCH')
    values = normalized.split(header, 1)[1].split('; do\n', 1)[0]
    markers = shlex.split(values)
    if len(markers) != len(set(markers)):
        raise AssertionError('CURRENT_ENGINE_GATE_DUPLICATE')
    return markers


def verify_runtime_layout(files, gate=GATE):
    declared = engine_gate_markers(gate, 'incremental_layout_marker')
    if declared != RUNTIME_LAYOUT_MARKERS:
        raise AssertionError('CURRENT_RUNTIME_LAYOUT_GATE_MISMATCH')
    source = files[DOCKER].replace('\\\n', ' ')
    # Interpret executable statements; comments, wrong modes, destinations,
    # extra binaries and changed legal-source sets are not equivalent COPYs.
    installs = re.findall(r'(?:^|[;\n])\s*install -m 0755 (\S+) (\S+)(?=\s*;)', source)
    installs = [list(row) for row in installs if row[1].startswith('/out/runtime-bin/')]
    if installs != RUNTIME_BINARIES:
        raise AssertionError('CURRENT_RUNTIME_BINARY_LAYOUT_MISMATCH')
    copies = re.findall(r'(?:^|[;\n])\s*cp -a\s+([^;\n]+)(?=\s*;)', source)
    legal = [row.split() for row in copies if row.split()[-1].startswith('/out/runtime-licenses/')]
    if legal != RUNTIME_LEGAL:
        raise AssertionError('CURRENT_RUNTIME_LEGAL_LAYOUT_MISMATCH')
    for marker in RUNTIME_LAYOUT_MARKERS:
        if marker not in files[DOCKER]:
            raise AssertionError('CURRENT_RUNTIME_LAYOUT_SOURCE_MISMATCH')
        if marker.startswith('test '):
            command = marker.rstrip(';')
            if len(re.findall(r'(?:^|[;\n])\s*' + re.escape(command) + r'(?=\s*(?:;|\n|$))', source)) != 1:
                raise AssertionError('CURRENT_RUNTIME_LAYOUT_GUARD_BYPASS')
    expected = [
        'COPY --from=release_artifacts --chmod=0755 /out/runtime-bin/ /usr/bin/',
        'COPY --from=release_artifacts /out/runtime-licenses/ /usr/share/licenses/pasturestack/',
    ]
    actual = [line for line in files[DOCKER].splitlines()
              if line.startswith('COPY ') and re.search(r'/out/runtime-(?:bin|licenses)/', line)]
    stages = re.findall(r'^FROM .+$', files[DOCKER], re.M)
    bundle_stages = re.findall(r'^FROM ghcr\.io/pasturestack/ubuntu-security-backports:v0\.1\.1@sha256:'
                               r'[0-9a-f]{64} AS ubuntu_security_backports$',
                               files[DOCKER], re.M)
    if len(bundle_stages) != 1:
        raise AssertionError('CURRENT_RUNTIME_AGGREGATE_COPY_MISMATCH')
    expected_stages = [
        bundle_stages[0],
        'FROM ${ARTIFACT_HELPER_IMAGE} AS temurin_security_runtime',
        'FROM ${ARTIFACT_HELPER_IMAGE} AS console_broker_build',
        'FROM scratch AS component_input',
        'FROM ${ARTIFACT_HELPER_IMAGE} AS release_artifacts',
        'FROM ${UBUNTU_SECURITY_IMAGE} AS rsync_security_package',
        'FROM ${UBUNTU_SECURITY_IMAGE} AS runtime_security_packages',
        'FROM ${BASE_IMAGE}',
    ]
    if actual != expected or stages != expected_stages:
        raise AssertionError('CURRENT_RUNTIME_AGGREGATE_COPY_MISMATCH')
    if files[DOCKER].splitlines().count('COPY --from=temurin_security_runtime /out/java/ /opt/java/openjdk/') != 1:
        raise AssertionError('CURRENT_JDK_SECURITY_RUNTIME_COPY_MISMATCH')


def verify_incremental_contract(files, gate=GATE):
    for variable, name, markers in INCREMENTAL_CONTRACTS:
        declared = engine_gate_markers(gate, variable)
        if declared != markers:
            raise AssertionError('CURRENT_INCREMENTAL_GATE_CONTRACT_MISMATCH')
        for marker in markers:
            if marker not in files[name]:
                raise AssertionError('CURRENT_INCREMENTAL_SOURCE_CONTRACT_MISMATCH')
            if variable == 'api_explorer_release_marker' and marker.startswith(('ARG ', 'COPY ', 'ENV ')):
                occurrences = 2 if marker.startswith(('ARG API_EXPLORER_RELEASE_TAG=', 'ARG API_EXPLORER_ARTIFACT_SHA256=', 'ARG API_EXPLORER_COMMIT=')) else 1
                if files[name].splitlines().count(marker) != occurrences:
                    raise AssertionError('CURRENT_API_EXPLORER_STAGE_FLOW_MISMATCH')
            # Commands, unlike ARG/COPY/ENV text, must remain executable and
            # fail closed. A comment or "|| true" is not an equivalent guard.
            if marker.endswith(';'):
                source = files[name].replace('\\\n', ' ')
                command = marker[:-1]
                pattern = (r'(?:^|[;\n])\s*(?:(?:do|then)\s+)?' + re.escape(command)
                           + r'(?=\s*(?:;|\n|$))')
                if len(re.findall(pattern, source)) != 1:
                    raise AssertionError('CURRENT_INCREMENTAL_GUARD_BYPASS')
    verify_runtime_layout(files, gate)


def verify_load_balancer_contract(files, gate=GATE):
    try:
        defaults = engine_gate_markers(gate, 'current_lb_default_marker')
        runtime = engine_gate_markers(gate, 'current_lb_runtime_marker')
    except AssertionError as error:
        raise AssertionError('CURRENT_LB_GATE_CONTRACT_MISMATCH') from error
    if defaults != LB_DEFAULT_MARKERS or runtime != LB_RUNTIME_MARKERS:
        raise AssertionError('CURRENT_LB_GATE_CONTRACT_MISMATCH')
    final_stage = files[DOCKER].rsplit('\nFROM ', 1)[-1]
    if any(final_stage.splitlines().count(marker) != 1 for marker in LB_DEFAULT_MARKERS):
        raise AssertionError('CURRENT_LB_FINAL_STAGE_DEFAULT_MISMATCH')
    if re.search(r'^ENV (?:CATTLE|RC16)_LB_INSTANCE_IMAGE(?:_UUID)?=', final_stage, re.M):
        raise AssertionError('CURRENT_LB_OPERATOR_OVERRIDE_FORCED')
    for service in ('load-balancer-swarm', 'load-balancer'):
        block = files[COMPOSE].split('\n' + service + ':\n', 1)[-1].split('\n\n', 1)[0]
        images = re.findall(r'^  image: (.+)$', block, re.M)
        if images != [LB_IMAGE]:
            raise AssertionError('CURRENT_LB_COMPOSE_REFERENCE_MISMATCH')
    if any(marker not in files[BUILD] for marker in LB_RUNTIME_MARKERS):
        raise AssertionError('CURRENT_LB_RUNTIME_GATE_MISSING')
    readback = re.search(r'docker run --rm --network none --entrypoint sh "\$image" -eu -c \'\n(.*?)\n\'', files[BUILD], re.S)
    if not readback or readback[1].splitlines()[0].strip() != '. /usr/share/cattle/env_vars':
        raise AssertionError('CURRENT_LB_EFFECTIVE_ENV_READBACK_MISSING')
    for marker in LB_RUNTIME_MARKERS[2:]:
        if [line.strip() for line in readback[1].splitlines()].count(marker) != 1:
            raise AssertionError('CURRENT_LB_READBACK_GUARD_BYPASS')
    references = files[IMAGE_REFERENCES]
    for marker in (
        'approved_balancer="${approved_registry}/load-balancer-service:v0.9.38"',
        'historical_balancer="${approved_registry}/load-balancer-service:v0.9.27"',
        '"ENV DEFAULT_CATTLE_LB_INSTANCE_IMAGE=${approved_balancer}" \\\n    server/Dockerfile.web-compose-release',
        '"ENV DEFAULT_CATTLE_LB_INSTANCE_IMAGE=${historical_balancer}" \\\n    server/Dockerfile',
        '"APPROVED_LB_IMAGE=\\"${historical_balancer}\\""',
    ):
        present = marker in references.splitlines() if marker.startswith(('approved_balancer=', 'historical_balancer=')) else marker in references
        if not present:
            raise AssertionError('CURRENT_LB_HISTORICAL_REFERENCE_BOUNDARY_MISSING')


def verify(files, gate=GATE):
    # Extract the actual single-quoted require_marker calls. Membership has the
    # same fixed-string semantics as the unchanged gate's grep -Fq -- invocation.
    paths = {'$release_dockerfile': DOCKER, '$build_script': BUILD, COMPATIBILITY: COMPATIBILITY}
    actual = {}
    for line in gate.replace('\\\n', ' ').splitlines():
        if line.startswith('require_marker ') and any(code in line for code in EXPECTED):
            parts = shlex.split(line)
            if len(parts) != 4 or parts[3] in actual:
                raise AssertionError('CURRENT_MARKER_SHAPE_OR_DUPLICATE')
            actual[parts[3]] = (paths[parts[1]], parts[2])
    if actual != EXPECTED:
        raise AssertionError('CURRENT_GATE_PIN_MISMATCH')
    for code, (name, marker) in actual.items():
        if marker not in files[name]:
            raise AssertionError(code)
    for code, (name, variable, markers) in ENGINE_EXPECTED.items():
        declared = engine_gate_markers(gate, variable)
        if any(marker not in declared for marker in markers):
            raise AssertionError('CURRENT_ENGINE_GATE_PIN_MISMATCH')
        if any(marker not in files[name] for marker in markers):
            raise AssertionError(code)
    for code in ('SERVER_VOLUME_NATIVE_READ_ONLY_BUILD_GATE_MISSING',
                 'SERVER_VOLUME_NATIVE_READ_ONLY_RUNTIME_GATE_MISSING'):
        name, marker = EXPECTED[code]
        # Require the actual fail-closed pipeline, not a detached grep/comment.
        source = files[name].replace('\\\n', ' ')
        pipeline = (r'(?:^|[;\n])\s*unzip -p "\$\{resources_jar\}" '
                    r'schema/user/user-auth\.json\s*\|\s*' + re.escape(marker)
                    + r'(?=\s*(?:;|\n|$))')
        if len(re.findall(pipeline, source)) != 1:
            raise AssertionError(code)
    for code in CREATE_RESPONSE_CODES:
        name, marker = EXPECTED[code]
        source = files[name].replace('\\\n', ' ')
        pipeline = (r'(?:^|[;\n])\s*' + re.escape(marker)
                    + r'(?=\s*(?:;|\n|$))')
        if len(re.findall(pipeline, source)) != 1:
            raise AssertionError(code)
    for upper, lower, value in CATALOG_FIELDS:
        if files[DOCKER].splitlines().count('ARG CATALOG_SERVICE_' + upper + '=' + value) != 2:
            raise AssertionError('CURRENT_CATALOG_STAGE_PIN_MISMATCH')
    for variable, name in (('catalog_release_marker', DOCKER), ('catalog_build_marker', BUILD)):
        for marker in engine_gate_markers(gate, variable):
            if marker not in files[name]:
                raise AssertionError('CURRENT_CATALOG_FLOW_MISMATCH')
            if marker.startswith('echo ') and '| sha256sum -c -' in marker:
                source = files[name].replace('\\\n', ' ')
                pipeline = r'(?:^|[;\n])\s*' + re.escape(marker) + r'(?=\s*(?:;|\n|$))'
                if len(re.findall(pipeline, source)) != 1:
                    raise AssertionError('CURRENT_CATALOG_HASH_BYPASS')
    if 'and .["@id"] == "https://github.com/PastureStack/server/security/openvex/v1.6.619"' not in gate:
        raise AssertionError('CURRENT_VEX_GATE_PIN_MISMATCH')
    if '"$vendor_pending_fixture" v1.6.619 >/dev/null' not in gate:
        raise AssertionError('CURRENT_VENDOR_GATE_PIN_MISMATCH')
    if json.loads(files[VEX]).get('@id') != 'https://github.com/PastureStack/server/security/openvex/v1.6.619':
        raise AssertionError('CURRENT_VEX_RELEASE_MISMATCH')
    if json.loads(files[VENDOR]).get('release') != 'v1.6.619':
        raise AssertionError('CURRENT_VENDOR_RELEASE_MISMATCH')
    if 'SERVER_API_EXPLORER_PATCH_OK release=v1.6.619 base=v1.6.460 engine=0.183.402 web_console=1.6.255 catalog_service=0.20.21 ' not in gate:
        raise AssertionError('CURRENT_SUMMARY_MISMATCH')
    verify_incremental_contract(files, gate)
    verify_load_balancer_contract(files, gate)


def previous_gate(gate=GATE):
    # Only quoted current markers are changed; unrelated gates may evolve freely.
    replacements = {}
    for name, marker in EXPECTED.values():
        if name == COMPATIBILITY:
            continue  # Published508 history does not become a stale candidate.
        if stale(marker) != marker:
            replacements["'" + marker + "' "] = "'" + stale(marker) + "' "
    replacements.update({
        'and .["@id"] == "https://github.com/PastureStack/server/security/openvex/v1.6.619"':
            'and .["@id"] == "https://github.com/PastureStack/server/security/openvex/v1.6.521"',
        '"$vendor_pending_fixture" v1.6.619 >/dev/null':
            '"$vendor_pending_fixture" v1.6.521 >/dev/null',
        'SERVER_API_EXPLORER_PATCH_OK release=v1.6.619 base=v1.6.460 engine=0.183.402 web_console=1.6.255 catalog_service=0.20.21 ':
            'SERVER_API_EXPLORER_PATCH_OK release=v1.6.521 base=v1.6.460 engine=0.183.340 web_console=1.6.181 catalog_service=0.20.12 ',
    })
    for marker, stale_marker in replacements.items():
        if gate.count(marker) != 1:
            raise AssertionError('UNEXPECTED_CURRENT_MARKER_SHAPE')
        gate = gate.replace(marker, stale_marker)
    # Synthetic mutation leaves current engine pins; separate tests reject337.
    return gate


class Tests(unittest.TestCase):
    def test_qualified_p11_vex_keeps_versions_and_statuses_separate(self):
        start = GATE.index('jq -e \'\n  ["CVE-2026-107928"') + len("jq -e '\n")
        query = GATE[start:GATE.index('\n\' "$runtime_vex"', start)]
        original = json.loads(FILES[VEX])

        def accepted(document):
            return subprocess.run(['jq', '-e', query], input=json.dumps(document),
                                  text=True, capture_output=True).returncode == 0

        self.assertTrue(accepted(original))
        selected = [item for item in original['statements']
                    if item['vulnerability']['name'] == 'CVE-2026-13757']
        self.assertEqual({item['status'] for item in selected}, {'fixed', 'not_affected'})
        fixed = next(item for item in selected if item['status'] == 'fixed')
        legacy = next(item for item in selected if item['status'] == 'not_affected')
        self.assertEqual(len(fixed['products']), 1)
        for mutation in ('missing_fixed', 'broadened_product', 'wrong_version',
                         'wrong_status', 'duplicate_product', 'legacy_custom_overlap'):
            document = json.loads(json.dumps(original))
            current = next(item for item in document['statements']
                           if item['vulnerability']['name'] == 'CVE-2026-13757'
                           and item['status'] == 'fixed')
            if mutation == 'missing_fixed':
                document['statements'].remove(current)
            elif mutation == 'broadened_product':
                current['products'].append({'@id': fixed['products'][0]['@id'].replace('/libp11-kit0@', '/p11-kit@')})
            elif mutation == 'wrong_version':
                current['products'] = legacy['products']
            elif mutation == 'wrong_status':
                current['status'] = 'not_affected'
            elif mutation == 'duplicate_product':
                current['products'].append(current['products'][0])
            else:
                prior = next(item for item in document['statements']
                             if item['vulnerability']['name'] == 'CVE-2026-13757'
                             and item['status'] == 'not_affected')
                prior['products'] = fixed['products']
            with self.subTest(mutation=mutation):
                self.assertFalse(accepted(document))

    def test_required_snapshot_index_failure_stops_before_install(self):
        source = (REPO / 'server/scripts/download-ubuntu-security-updates.sh').read_text(encoding='utf-8')
        update = next(line for line in source.splitlines() if line.startswith('apt_security update'))
        download = 'apt_security --print-uris download'
        self.assertEqual('apt_security update --error-on=any', update)
        self.assertLess(source.index(update), source.index(download))
        commands = [update, download + ' package=1.0']

        shell = shutil.which('sh')
        if not shell and os.name == 'nt':
            git = shutil.which('git')
            candidate = pathlib.Path(git).resolve().parents[1] / 'usr/bin/sh.exe' if git else None
            shell = str(candidate) if candidate and candidate.is_file() else None
        self.assertIsNotNone(shell, 'A POSIX shell is required; do not skip the build flow check')
        with tempfile.TemporaryDirectory(prefix='server-apt-index-') as directory:
            work = pathlib.Path(directory)
            shim = work / 'apt-get'
            shim.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$APT_TEST_CALLS"\n'
                            'if [ "$1" = update ] && [ "$APT_TEST_FAILED_INDEX" = 1 ]; then\n'
                            '  case " $* " in *" --error-on=any "*) exit 100;; esac\n'
                            'fi\nexit 0\n', encoding='utf-8')
            shim.chmod(0o755)
            for failed in ('0', '1'):
                calls = work / ('calls-' + failed)
                env = dict(os.environ, APT_TEST_CALLS=calls.as_posix(), APT_TEST_FAILED_INDEX=failed)
                script = 'set -e\nPATH="$PWD:$PATH"\nexport PATH\napt_security() { apt-get "$@"; }\n' + '\n'.join(commands)
                result = subprocess.run([shell, '-c', script], cwd=work, env=env, capture_output=True, text=True, timeout=15)
                self.assertEqual(100 if failed == '1' else 0, result.returncode, result.stderr)
                self.assertEqual(commands[:1] if failed == '1' else commands,
                                 ['apt_security ' + row for row in calls.read_text(encoding='utf-8').splitlines()])
            # The pre-fix warning-only update continues to install: keep that
            # exact regression observable rather than merely matching a string.
            calls = work / 'calls-before'
            env = dict(os.environ, APT_TEST_CALLS=calls.as_posix(), APT_TEST_FAILED_INDEX='1')
            before = script.replace('apt_security update --error-on=any', 'apt_security update')
            result = subprocess.run([shell, '-c', before], cwd=work, env=env, capture_output=True, text=True, timeout=15)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(2, len(calls.read_text(encoding='utf-8').splitlines()))

    def test_current_agent_defaults_keep_explicit_operator_overrides(self):
        image = 'ghcr.io/pasturestack/node-agent:v1.2.37'
        final_stage = FILES[DOCKER].rsplit('\nFROM ', 1)[-1]
        for name in ('DEFAULT_CATTLE_AGENT_IMAGE', 'DEFAULT_CATTLE_BOOTSTRAP_REQUIRED_IMAGE'):
            self.assertEqual(final_stage.splitlines().count('ENV ' + name + '=' + image), 1)
            self.assertIn(name + '=' + image, FILES[BUILD])
        self.assertIsNone(re.search(
            r'^ENV (CATTLE_AGENT_IMAGE|CATTLE_BOOTSTRAP_REQUIRED_IMAGE|RC16_AGENT_IMAGE)=',
            final_stage, re.M))
        startup = (REPO / 'server/artifacts/cattle.sh').read_text(encoding='utf-8')
        self.assertIn('CATTLE_BOOTSTRAP_REQUIRED_IMAGE="${CATTLE_BOOTSTRAP_REQUIRED_IMAGE:-$RC16_AGENT_IMAGE}"', startup)
        self.assertIn('SERVER_CURRENT_AGENT_OPERATOR_OVERRIDE_FORCED', FILES[IMAGE_REFERENCES])

    def test_load_balancer_source_defaults_compose_and_effective_readback(self):
        verify_load_balancer_contract(FILES)
        for path in ('server/Dockerfile', 'server/Dockerfile.runtime-hotfix', 'server/Dockerfile.api-explorer-patch'):
            source = (REPO / path).read_text(encoding='utf-8')
            self.assertIn('ENV DEFAULT_CATTLE_LB_INSTANCE_IMAGE=ghcr.io/pasturestack/load-balancer-service:v0.9.27', source)
        self.assertNotIn('UPDATE setting', FILES[DOCKER] + FILES[BUILD])

    def test_load_balancer_old_defaults_missing_copy_forced_override_and_disabled_readback_rejected(self):
        mutations = [
            (DOCKER, FILES[DOCKER].replace(LB_DEFAULT_MARKERS[0], LB_DEFAULT_MARKERS[0].replace('v0.9.38', 'v0.9.27'))),
            (DOCKER, FILES[DOCKER].replace(LB_DEFAULT_MARKERS[2], '# ' + LB_DEFAULT_MARKERS[2])),
            (DOCKER, FILES[DOCKER] + '\nENV CATTLE_LB_INSTANCE_IMAGE=' + LB_IMAGE + '\n'),
            (COMPOSE, FILES[COMPOSE].replace(LB_IMAGE, LB_IMAGE.replace('v0.9.38', 'v0.9.27'), 1)),
            (BUILD, FILES[BUILD].replace(LB_RUNTIME_MARKERS[2], '# ' + LB_RUNTIME_MARKERS[2])),
            (BUILD, FILES[BUILD].replace(LB_RUNTIME_MARKERS[-1], LB_RUNTIME_MARKERS[-1] + ' || true')),
            (BUILD, FILES[BUILD].replace('. /usr/share/cattle/env_vars', '# no inherited environment readback')),
            (IMAGE_REFERENCES, FILES[IMAGE_REFERENCES].replace('historical_balancer=', 'removed_historical_balancer=')),
        ]
        for marker_to_remove in (LB_DEFAULT_MARKERS[-1],):
            mutations.append((DOCKER, FILES[DOCKER].replace(marker_to_remove, '# missing recommendation')))
        marker = LB_DEFAULT_MARKERS[0] + '\n'
        moved = FILES[DOCKER].replace(marker, '').replace('FROM ${BASE_IMAGE}', marker + 'FROM ${BASE_IMAGE}')
        mutations.append((DOCKER, moved))
        for path, source in mutations:
            self.assertNotEqual(source, FILES[path], 'Negative control must actually change its input')
            with self.subTest(path=path, mutation=source[-80:]):
                with self.assertRaisesRegex(AssertionError, 'CURRENT_LB_'):
                    verify_load_balancer_contract(dict(FILES, **{path: source}))
        with self.assertRaisesRegex(AssertionError, 'CURRENT_LB_GATE_CONTRACT_MISMATCH'):
            verify_load_balancer_contract(FILES, GATE.replace('current_lb_default_marker', 'removed_lb_default_marker'))

    def test_ca_bootstrap_keeps_verified_official_security_package_bytes(self):
        current_url = 'https://security.ubuntu.com/ubuntu/pool/main/c/ca-certificates/ca-certificates_20261130ubuntu0.26.04.1_all.deb'
        historical_url = 'https://snapshot.ubuntu.com/ubuntu/20261104T000000Z/pool/main/c/ca-certificates/ca-certificates_20260816ubuntu0.26.04.1_all.deb'
        for path in (DOCKER, 'server/Dockerfile', 'server/Dockerfile.api-explorer-patch',
                     'Dockerfile', 'agent-base/Dockerfile'):
            if path == 'agent-base/Dockerfile':
                url, digest = current_url.replace('20261130ubuntu0.26.04.1','20260816ubuntu0.26.04.2'), 'a7e3bf769aec16ba21ca39cba180d6d311dafcbae68346a05f137c5cc26c9ca6'
            elif path == DOCKER:
                url, digest = current_url, '58af3bdb701e0f75da14635ac1442629c4f8ec4183e63995a005f9b365186a6a'
            else:
                url, digest = (
                historical_url, '5b6326f1932cfd7be57130561dc78192f09ed9f58bfbe6606ed0c50510c3b6cd')
            pattern = re.compile(r'^ADD --checksum=sha256:' + digest + r'\s+'
                                 + re.escape(url) + r'\s+/tmp/ca-certificates\.deb\s*$', re.M)
            source = (REPO / path).read_text(encoding='utf-8').replace('\\\n', ' ')
            with self.subTest(path=path):
                self.assertEqual(len(pattern.findall(source)), 1)
                self.assertNotIn('ca-certificates_20260601~26.04.1_all.deb', source)
                self.assertNotIn('https://archive.ubuntu.com/ubuntu/pool/main/c/ca-certificates/', source)
                self.assertIsNone(pattern.search(source.replace(digest, '0' * 64)))
                self.assertIsNone(pattern.search(source.replace(url, url.rsplit('/', 1)[0] + '/latest.deb')))
        self.assertIn("ca_bootstrap_url='" + current_url + "'", GATE)
        self.assertIn("ca_bootstrap_url='" + historical_url + "'", GATE)
        self.assertIn('SERVER_CA_CERTIFICATES_UNREVIEWED_BOOTSTRAP_SOURCE_BLOCKED', GATE)
        self.assertIn('SERVER_CA_CERTIFICATES_BOOTSTRAP_HASH_MISSING', GATE)
        recipe = FILES[DOCKER]
        self.assertEqual(recipe.count('ARG CA_CERTIFICATES_PACKAGE_VERSION=20261130ubuntu0.26.04.1'), 2)
        self.assertIn('cp /tmp/ca-certificates.deb "/out/packages/ca-certificates_${CA_CERTIFICATES_PACKAGE_VERSION}_all.deb"', recipe)
        self.assertIn('test "$(dpkg-query -W -f=\'${Version}\' ca-certificates)" = "${CA_CERTIFICATES_PACKAGE_VERSION}"', recipe)

    def test_official_curl_fixed_debs_are_pinned_outside_the_unchanged_snapshot(self):
        recipe, builder = FILES[DOCKER], FILES[BUILD]
        version = '8.18.0-1ubuntu2.9'
        expected = {
            'curl': 'e4b7e372b6c276decd03b2c355ce8793c6565df871f4200f99aee61fb5b4ce6c',
            'libcurl3t64-gnutls': '769cfaf793ab8a6f8c01e12dd5cf77f085719bcfe74e66bbb23eb815ada59cbb',
            'libcurl4t64': '6cdaee677c3c8f56c081ff5dec02130ac63925801c3db3a6ee18b2b47f3d5a43',
        }
        declared = engine_gate_markers(GATE, 'release_curl_official_deb_marker')
        normalized = recipe.replace('\\\n', ' ')
        for package, digest in expected.items():
            url = 'https://security.ubuntu.com/ubuntu/pool/main/c/curl/' + package + '_' + version + '_amd64.deb'
            pattern = (r'^ADD --checksum=sha256:' + digest + r'\s+' + re.escape(url)
                       + r'\s+/tmp/' + re.escape(package) + r'[.]deb\s*$')
            self.assertRegex(normalized, re.compile(pattern, re.M))
            self.assertIn('ADD --checksum=sha256:' + digest, declared)
            self.assertIn(url, declared)
        self.assertEqual(recipe.count('ARG CURL_PACKAGE_VERSION=' + version), 2)
        self.assertEqual(recipe.count('ARG UBUNTU_RUNTIME_SECURITY_SNAPSHOT=20261002T000000Z'), 1)
        self.assertNotRegex(recipe, r'apt-get download\s+\\\s*\n\s*"curl=')
        copy = 'cp "/tmp/${package}.deb" "/out/packages/${package}_${CURL_PACKAGE_VERSION}_amd64.deb"'
        self.assertIn(copy, declared)
        self.assertIn(copy + ';', recipe)
        self.assertIn('PASTURESTACK_CURL_PACKAGE_VERSION=' + version, builder)
        self.assertIn('"' + version + '"', builder)
        self.assertNotIn('8.18.0-1ubuntu2.7', recipe + builder + FILES[VEX] + GATE)
        for field in ('Package', 'Version', 'Architecture'):
            self.assertIn('dpkg-deb -f "${package_file}" ' + field, recipe)
        fixed = next(item for item in json.loads(FILES[VEX])['statements']
                     if item['vulnerability']['name'] == 'CVE-2026-8932')
        self.assertEqual(fixed['status'], 'fixed')
        self.assertEqual({item['@id'] for item in fixed['products']},
                         {'pkg:deb/ubuntu/' + package + '@' + version + '?arch=amd64&distro=ubuntu-26.04'
                          for package in expected})

    def test_official_curl_gate_rejects_replaced_deb_inputs(self):
        declared = engine_gate_markers(GATE, 'release_curl_official_deb_marker')
        recipe = FILES[DOCKER]
        self.assertEqual(len(declared), 7)
        self.assertTrue(all(marker in recipe for marker in declared))
        for marker in declared:
            replacements = ['REMOVED_CURL_PIN']
            if '8.18.0-1ubuntu2.9' in marker:
                replacements.append(marker.replace('8.18.0-1ubuntu2.9', '8.18.0-1ubuntu2.7'))
            if 'ADD --checksum=sha256:' in marker:
                replacements.append('ADD --checksum=sha256:' + '0' * 64)
            for replacement in replacements:
                with self.subTest(marker=marker, replacement=replacement):
                    mutated = recipe.replace(marker, replacement)
                    self.assertFalse(all(required in mutated for required in declared),
                                     'the actual require_marker set rejects a removed, stale or wrong-hash input')

    def test_current_security_snapshot_and_readback_are_not_the_old_bootstrap_snapshot(self):
        recipe, builder = FILES[DOCKER], FILES[BUILD]
        self.assertEqual(recipe.count('ARG UBUNTU_CURRENT_SECURITY_SNAPSHOT=20261203T200000Z'), 2)
        self.assertIn('PASTURESTACK_SECURITY_SNAPSHOT=${UBUNTU_CURRENT_SECURITY_SNAPSHOT}', recipe)
        self.assertIn('ENV PASTURESTACK_OPENSSL_SECURITY_SNAPSHOT=${UBUNTU_CURRENT_SECURITY_SNAPSHOT}', recipe)
        self.assertIn('PASTURESTACK_SECURITY_SNAPSHOT=20261127T000000Z', recipe)
        self.assertIn('PASTURESTACK_EXPAT_PACKAGE_VERSION=2.7.4-1ubuntu0.4', recipe)
        self.assertIn('ARG UBUNTU_CURRENT_SECURITY_SNAPSHOT=20261203T200000Z', GATE)
        self.assertIn('ENV PASTURESTACK_OPENSSL_SECURITY_SNAPSHOT=${UBUNTU_CURRENT_SECURITY_SNAPSHOT}', GATE)
        for marker in ('version_at_least bsdutils 1:2.41.3-3ubuntu2.4',
                       'version_at_least git 1:2.53.0-1ubuntu1.2',
                       'version_at_least libexpat1 2.7.4-1ubuntu0.4'):
            self.assertIn(marker, builder)

    def test_official_dbi_security_update_is_isolated_and_hash_pinned(self):
        recipe, builder = FILES[DOCKER], FILES[BUILD]
        # DBI .6 requires Perl >= .5. The same checked Perl installer must run
        # before the ordinary package transaction; a later repair is too late.
        perl_install='sh /tmp/pasturestack-security-input/install-ubuntu-security-updates.sh /usr/share/pasturestack/security/ubuntu-perl-security.lock /tmp/pasturestack-runtime-security/perl-security-updates;'
        dbi_install='dpkg -i packages/*.deb;'
        self.assertEqual(recipe.count(perl_install),1)
        self.assertEqual(recipe.count(dbi_install),1)
        self.assertLess(recipe.index(perl_install),recipe.index(dbi_install))
        digest = 'cd8ee7dac0c0df786c34c9e9bf9c51cf555f13b079c1f1e60b4a953a6827ea32'
        url = 'https://security.ubuntu.com/ubuntu/pool/main/libd/libdbi-perl/libdbi-perl_1.647-1ubuntu0.26.04.6_amd64.deb'
        self.assertIn('ADD --checksum=sha256:' + digest, recipe)
        self.assertIn(url, recipe)
        self.assertEqual(recipe.count('ARG LIBDBI_PERL_PACKAGE_VERSION=1.647-1ubuntu0.26.04.6'), 2)
        self.assertNotIn('apt-get download "libdbi-perl=', recipe)
        self.assertIn('cp /tmp/libdbi-perl.deb "/out/packages/libdbi-perl_${LIBDBI_PERL_PACKAGE_VERSION}_amd64.deb"', recipe)
        self.assertIn('PASTURESTACK_LIBDBI_PERL_PACKAGE_VERSION=1.647-1ubuntu0.26.04.6', builder)
        self.assertIn('ARG UBUNTU_RUNTIME_SECURITY_SNAPSHOT=20261002T000000Z', recipe)
        self.assertNotIn('1.647-1ubuntu0.26.04.3', recipe + builder + GATE)
        self.assertNotIn('1.647-1ubuntu0.26.04.4', recipe + builder + GATE)
        for marker in ('Package)" = libdbi-perl', 'Architecture)" = amd64', 'Version)" = "${LIBDBI_PERL_PACKAGE_VERSION}"',
                       'sha256sum -c /usr/share/pasturestack/security/libdbi-perl-runtime.sha256', 'Unexpected DBI runtime version'):
            self.assertIn(marker, recipe)

    def test_runtime_aggregate_keeps_twelve_binaries_seven_legal_inputs_plus_browser_sbom_and_two_copies(self):
        verify_runtime_layout(FILES)
        self.assertEqual(len(RUNTIME_BINARIES), 12)
        self.assertEqual(len(RUNTIME_LEGAL), 7)
        for command in (['install -m 0755 ' + ' '.join(row) + ';' for row in RUNTIME_BINARIES]
                        + ['cp -a ' + ' '.join(row) + ';' for row in RUNTIME_LEGAL]):
            normalized = FILES[DOCKER].replace('\\\n', ' ')
            pattern = r'\s+'.join(re.escape(part) for part in command.split())
            found = re.search(pattern, normalized)
            self.assertIsNotNone(found)
            for replacement in ('# ' + found.group(), found.group().replace('/out/', '/wrong/', 1),
                                found.group()[:-1] + ' || true;'):
                with self.subTest(command=command, replacement=replacement):
                    mutated = normalized[:found.start()] + replacement + normalized[found.end():]
                    with self.assertRaisesRegex(AssertionError, 'CURRENT_RUNTIME_.*(?:MISMATCH|BYPASS)'):
                        verify_runtime_layout(dict(FILES, **{DOCKER: mutated}))
        for marker in RUNTIME_LAYOUT_MARKERS:
            with self.subTest(gate=marker):
                with self.assertRaisesRegex(AssertionError, 'CURRENT_RUNTIME_LAYOUT_GATE_MISMATCH'):
                    verify_runtime_layout(FILES, GATE.replace(marker, 'REMOVED_LAYOUT_GATE'))
        for marker in (
            'COPY --from=release_artifacts --chmod=0755 /out/runtime-bin/ /usr/bin/',
            'COPY --from=release_artifacts /out/runtime-licenses/ /usr/share/licenses/pasturestack/',
            'test "$(find /out/runtime-bin -mindepth 1 -maxdepth 1 -type f | wc -l)" -eq 21;',
            'test "$(find /out/runtime-licenses -mindepth 1 -maxdepth 1 -type d | wc -l)" -eq 8;',
            'test -z "$(find /out/runtime-bin /out/runtime-licenses -type l -print -quit)"',
        ):
            for replacement in ('# ' + marker, marker.replace('0755', '0644').replace('-eq 12', '-eq 11').replace('-eq 8', '-eq 7'),
                                marker.rstrip(';') + ' || true;'):
                if replacement == marker:
                    continue
                with self.subTest(marker=marker, bypass=replacement):
                    with self.assertRaisesRegex(AssertionError, 'CURRENT_RUNTIME_.*(?:MISMATCH|BYPASS)'):
                        verify_runtime_layout(dict(FILES, **{DOCKER: FILES[DOCKER].replace(marker, replacement)}))

    def test_other_formal_component_coordinates_and_stale_inputs_fail_closed(self):
        coordinates = [
    [
        "AUTHENTICATION_SERVICE",
        "authentication_service",
        "0.4.49",
        "fb442ba3535301e34823670ad29a185eb6976b86",
        "852f94a02bfc841a8ff25fd93900ce85ae7bda4050c75eaff9824b2ab3c42f93",
        "0c6576960a4e5189f1cc3cefde9b5f68fd346b26d904738ac8b6a548a9146eaf"
    ],
    [
        "WEBSOCKET_PROXY",
        "websocket_proxy",
        "0.23.21",
        "76037d7a12335577140a75f0fbab387aebdfec28",
        "b9e9f047974ea3e54fc6df5828570440f2c381ae551db3cc5723b52ce564448a",
        "d004f097f171946c758b6108e1755aa8f0bd02bc4ad451ace9d7ed41a2af3dbb"
    ],
    [
        "WEBHOOK_AUTOMATION_SERVICE",
        "webhook_automation_service",
        "0.10.8",
        "75e77604af8d6aed5cca2ca781917c5f3ea59714",
        "de32ceb01669295b3786316b5521a3201076e40bddbf7a0b7bf2c76ebbd1d367",
        "824c1dd4d5dd62fae3b343e7031697627f365da58c16054f9386dbd7c2c14eed"
    ],
    [
        "COMPOSE_EXECUTOR",
        "compose_executor",
        "0.14.48",
        "1ebc884c674b13ac44c94ebeadd7f2d59c2b7383",
        "e9816db1e209ecf125756436d6c56db9728598c6eed8f6e42958821e6a03862f",
        "fd201fc77275dd64bffcb41a7ce2c71c337eb38a21c2ddd3b86a052a6b3ac971"
    ],
    [
        "VSPHERE_CLI_BUNDLE",
        "vsphere_cli_bundle",
        "0.55.6",
        "c62f5d53e9d6b870a595326d99a0a808a9f52872",
        "a00764952a3ac4d707aba104673cb44b71f09b881e391473f260540e79785b1e",
        None
    ]
]

        def check(files, gate=GATE):
            for upper, lower, version, commit, archive, binary in coordinates:
                values = dict(VERSION=version, COMMIT=commit, ARCHIVE_SHA256=archive)
                if binary is not None:
                    values['BINARY_SHA256'] = binary
                for field, value in values.items():
                    docker_marker = 'ARG ' + upper + '_' + field + '=' + value
                    build_marker = lower + '_' + field.lower() + '=$' + '{' + upper + '_' + field + ':-' + value + '}'
                    self.assertIn(docker_marker, files[DOCKER])
                    self.assertIn(build_marker, files[BUILD])
                    self.assertIn(docker_marker, gate)
                    # The proxy's version is bound by the Docker/runtime gate;
                    # its producer and hashes are also bound in the build gate.
                    if not (upper == 'WEBSOCKET_PROXY' and field == 'VERSION'):
                        self.assertIn(build_marker, gate)
            self.assertIn('ARG GOVC_BINARY_SHA256=585ba65bbbabbb10c2d643a05ac0af3481f52d98e8db9fc5e38de7e8d2167289', files[DOCKER])

        check(FILES)
        for upper, lower, version, commit, archive, binary in coordinates:
            values = dict(VERSION=version, COMMIT=commit, ARCHIVE_SHA256=archive)
            if binary is not None:
                values['BINARY_SHA256'] = binary
            for field, value in values.items():
                markers = (
                    (DOCKER, 'ARG ' + upper + '_' + field + '=' + value),
                    (BUILD, lower + '_' + field.lower() + '=$' + '{' + upper + '_' + field + ':-' + value + '}'),
                )
                for name, marker in markers:
                    with self.subTest(component=upper, field=field, file=name):
                        with self.assertRaises(AssertionError):
                            check(dict(FILES, **{name: FILES[name].replace(marker, marker.replace(value, '0' * len(value)))}))
                        if marker in GATE:
                            with self.assertRaises(AssertionError):
                                check(FILES, GATE.replace(marker, 'REMOVED_FORMAL_PIN'))

    def test_current_go_producers_do_not_rewrite_historical_base_go(self):
        codeql = (REPO / '.github/workflows/codeql.yml').read_text(encoding='utf-8')
        compiler = codeql.split('- name: Set up the production Go compiler', 1)[1].split('- name:', 1)[0]
        self.assertIn("go-version: '1.27.5'", compiler)
        self.assertNotIn('1.27.2', compiler)
        self.assertIn('test "$(go env GOVERSION)" = \'go1.27.5\'', codeql)
        verify_incremental_contract(FILES)
        historical = (
            'ARG GO_BUILDER_IMAGE=golang:1.27.0-bookworm@sha256:ded31c68586d2e49e760acc2e65a884b23d032e9bbbed0ae0c55abd3fcaf4452',
            'ENV PASTURESTACK_RUNTIME_GO_VERSION=1.27.0',
        )
        base_patch = (REPO / 'server/Dockerfile.api-explorer-patch').read_text(encoding='utf-8')
        normalized = GATE.replace('\\\n', ' ')
        for marker in historical:
            self.assertIn(marker, base_patch)
            self.assertRegex(normalized, r'require_marker "\$dockerfile"\s+' + re.escape(shlex.quote(marker)))
        for name in (DOCKER, BUILD):
            with self.subTest(active=name):
                with self.assertRaisesRegex(AssertionError, 'CURRENT_INCREMENTAL_SOURCE_CONTRACT_MISMATCH'):
                    verify_incremental_contract(dict(FILES, **{name: FILES[name].replace('1.27.5', '1.27.3')}))

    def test_incremental_formal_producer_pins_and_every_missing_gate_rejected(self):
        verify_incremental_contract(FILES)
        for variable, name, markers in INCREMENTAL_CONTRACTS:
            for marker in markers:
                with self.subTest(name=name, missing=marker):
                    mutated = dict(FILES, **{name: FILES[name].replace(marker, 'REMOVED_INCREMENTAL_CONTRACT')})
                    with self.assertRaisesRegex(AssertionError, 'CURRENT_INCREMENTAL_SOURCE_CONTRACT_MISMATCH'):
                        verify_incremental_contract(mutated)
                with self.subTest(variable=variable, gate=marker):
                    shell_marker = shlex.quote(marker)
                    self.assertIn(shell_marker, GATE)
                    mutated_gate = GATE.replace(shell_marker, shlex.quote('REMOVED_GATE_CONTRACT'))
                    self.assertNotEqual(mutated_gate, GATE)
                    with self.assertRaisesRegex(AssertionError, 'CURRENT_INCREMENTAL_GATE_CONTRACT_MISMATCH'):
                        verify_incremental_contract(FILES, mutated_gate)
        producer_markers = INCREMENTAL_CONTRACTS[0][2]
        for marker in producer_markers:
            expected_count = 1 if marker.startswith('ARG COMPOSE_EXECUTOR_COMMIT=') else 2
            self.assertEqual(FILES[DOCKER].splitlines().count(marker), expected_count)
            field, value = marker.split('=', 1)
            for invalid in ('PENDING_OFFICIAL_SOURCE', '0' * len(value)):
                with self.subTest(field=field, invalid=invalid):
                    with self.assertRaisesRegex(AssertionError, 'CURRENT_INCREMENTAL_SOURCE_CONTRACT_MISMATCH'):
                        verify_incremental_contract(dict(FILES, **{DOCKER: FILES[DOCKER].replace(marker, field + '=' + invalid)}))

    def test_new_producer_binary_alias_version_and_legal_commands_fail_closed(self):
        verify_incremental_contract(FILES)
        commands = INCREMENTAL_CONTRACTS[2][2]
        for marker in commands:
            if not marker.endswith(';'):
                continue
            for replacement in ('# ' + marker, marker[:-1] + ' || true;', marker[:-1] + ' || :;'):
                with self.subTest(marker=marker, bypass=replacement):
                    with self.assertRaisesRegex(AssertionError, 'CURRENT_(?:INCREMENTAL|RUNTIME)_.*(?:MISMATCH|BYPASS)'):
                        verify_incremental_contract(dict(FILES, **{DOCKER: FILES[DOCKER].replace(marker, replacement)}))
        for upper, version, digest, binary in (
            ('HOST_PROVISIONER', '0.39.14', '6debb6989351e32747fd02fcf71813dc08c670b991b045e4682479714685dd9e', '/usr/bin/host-provisioner.real'),
            ('SECRET_DELIVERY_API', '0.3.6', 'e589fc90ec66868a2b53cd71c8d031ab52e0c5e705e33d6e7135d96b790afffb', '/usr/bin/secret-delivery-api'),
            ('USAGE_TELEMETRY_AGENT', '0.4.6', '5782b753e4dc7fccc7a3df9faa68535297a453970a128a66d3846d3d0bd6fa6b', '/usr/bin/usage-telemetry-agent'),
        ):
            self.assertIn(digest + '  ' + binary, FILES[BUILD])
            self.assertIn('PASTURESTACK_' + upper + '_VERSION="' + '$' + '{' + upper.lower() + '_version}"', FILES[BUILD])

    def test_compose_executor_artifact_and_real_binary_keep_distinct_version_contracts(self):
        source = FILES[DOCKER]
        artifact = 'compose_version_output="$(/out/compose-executor --version 2>&1)"; \\\n    test "${compose_version_output}" = "compose-executor version ${COMPOSE_EXECUTOR_VERSION}";'
        runtime = 'compose_version_output="$(/usr/bin/compose-executor.real --version 2>&1)"; \\\n    test "${compose_version_output}" = "pasturestack-compose version ${COMPOSE_EXECUTOR_VERSION}";'
        # The producer dispatches by executable basename. Only the unrenamed
        # artifact uses the executor name; the installed .real binary is the CLI.
        self.assertEqual(source.count(artifact), 1)
        self.assertEqual(source.count(runtime), 1)
        self.assertIn(shlex.quote('test "${compose_version_output}" = "compose-executor version ${COMPOSE_EXECUTOR_VERSION}"'), GATE)
        self.assertIn('"pasturestack-compose version ${PASTURESTACK_COMPOSE_EXECUTOR_VERSION}"', FILES[BUILD])

    def test_cni025_source_pins_typed_qualifier_and_final_env_override(self):
        cni = {
            'VERSION': '0.2.9',
            'PRODUCER_COMMIT': '62b427cada629e6414e65569e8a70f4e054dbaae',
            'ARCHIVE_SHA256': 'c6e2ca47441c6704a5ffd5f3392826f6ab3a82e8867b20c7c68607da24563383',
            'BINARY_SHA256': '3bec840f9a497eb0b74adbce38b0917b9dc152e2c97f5554ed1fd272e5a390a2',
            'STARTUP_SHA256': 'f22b41f18d1733c037babed4d2e0474efeedc6017a96849d4309dd864f5f86d1',
            'PROVENANCE_SHA256': '6327fb3f51884b79e419c695037da74082f33988ab10df62a7ef3cc123788279',
        }
        def exact_cni_sources(files):
            for suffix, value in cni.items():
                upper = 'PER_HOST_SUBNET_' + suffix
                lower = upper.lower()
                if 'ARG ' + upper + '=' + value + '\n' not in files[DOCKER]:
                    raise ValueError('CNI025_EXACT_RECIPE_PIN_REQUIRED')
                if lower + '=${' + upper + ':-' + value + '}\n' not in files[BUILD]:
                    raise ValueError('CNI025_EXACT_BUILD_PIN_REQUIRED')
            for marker in (
                'COPY --from=release_artifacts --chown=0:0 --chmod=0644 /out/per-host-subnet.zip /usr/share/cattle/artifacts/per-host-subnet-${PER_HOST_SUBNET_VERSION}-windows-amd64.zip',
                'ENV RC16_PER_HOST_SUBNET_VERSION=${PER_HOST_SUBNET_VERSION}',
                'CATTLE_AGENT_PACKAGE_PER_HOST_SUBNET_URL=/usr/share/cattle/artifacts/per-host-subnet-%s-windows-amd64.zip',
                '"${HOST_API_VERSION}" "${NODE_AGENT_VERSION}" "${PER_HOST_SUBNET_VERSION}"',
            ):
                if marker not in files[DOCKER]:
                    raise ValueError('CNI025_FINAL_IMAGE_OVERRIDE_REQUIRED')
        exact_cni_sources(FILES)
        for suffix, value in cni.items():
            for path in (DOCKER, BUILD):
                broken = dict(FILES)
                broken[path] = broken[path].replace(value, 'wrong-cni-pin')
                with self.subTest(suffix=suffix, path=path), self.assertRaises(ValueError):
                    exact_cni_sources(broken)
        qualifier = (REPO / 'server/artifacts/prepare-nested-agent-scan.py').read_text(encoding='utf-8')
        self.assertIn("'producerSource': producer, 'provenanceReceiptSha256': provenance", qualifier)
        self.assertIn("'vcsMetadata': 'ABSENT_BY_PRODUCER_BUILDVCS_FALSE_CONTRACT'", qualifier)
        self.assertIn("records.append(cni_payload(rootfs, pins, output))", qualifier)

    def test_current_host_node_coordinates_match_official_original_bytes(self):
        coordinates = {
            'HOST_API_VERSION': '0.38.13',
            'HOST_API_RELEASE_TAG': 'v0.38.13',
            'HOST_API_COMMIT': '1e455a0da96b5c75602826c3f73e44d2c40982c2',
            'HOST_API_PACKAGE_ID': '1e455a0da96b5c75602826c3f73e44d2',
            'HOST_API_ARCHIVE_SHA256': '792d73f54bd74892a5990b929432dd681d0621e63af69a93e859169c5453cc6d',
            'HOST_API_BINARY_SHA256': '4ff61a317ba9b6be85e2d786f5d2702aedb50d3c93388734f7d74eba72d03a26',
            'HOST_API_APPLY_SHA256': '8a21f63099832afb571755011bbcf8d97710994a50c419b20700cbc31efced0f',
            'NODE_AGENT_VERSION': '0.13.41',
            'NODE_AGENT_COMMIT': '1bf4755f909202ab1fea8859268e8f5c26abe897',
            'NODE_AGENT_PACKAGE_ID': '1bf4755f909202ab1fea8859268e8f5c',
            'NODE_AGENT_ARCHIVE_SHA256': 'fa567fbf2d21962b9c18baa9aeef59baac1e61ed7b2bf0f002b93859d2f2a10f',
            'NODE_AGENT_BINARY_SHA256': '184c76276c02bfd8883d9ea9b9d6e26d7e1a0574e7a8239e47bfac07fb36bd31',
            'NODE_AGENT_APPLY_SHA256': 'dd8cb342518a43e7468cc121db5c4e44b16731f2620b77ea0fd03c02c03766a9',
            'NODE_AGENT_WINDOWS_ARCHIVE_SHA256': 'c762ef94f7f310c9c040c90ea2473539f9d971812f41a320b24e37ff038d125d',
            'NODE_AGENT_WINDOWS_BINARY_SHA256': '435acb339fa4fab0afa4bb91daebd4a4438a8333c6a886035365a9627c38b24a',
            'NODE_AGENT_WINDOWS_STARTUP_SHA256': 'e1e84e1c5125db2b8f0c1a83ada8294556cb2390de969398a2436d9481378fca',
        }
        repeated = {'HOST_API_VERSION', 'HOST_API_COMMIT', 'HOST_API_PACKAGE_ID',
                    'HOST_API_ARCHIVE_SHA256', 'NODE_AGENT_VERSION',
                    'NODE_AGENT_COMMIT', 'NODE_AGENT_ARCHIVE_SHA256'}

        def verify(files):
            for name, value in coordinates.items():
                rows = re.findall(r'^ARG ' + name + r'=(.+)$', files[DOCKER], re.M)
                if rows != [value] * (2 if name in repeated else 1):
                    raise ValueError('CURRENT_HOST_NODE_EXACT_RECIPE_COORDINATES')
                fallback = '${node_agent_commit:0:32}' if name == 'NODE_AGENT_PACKAGE_ID' else value
                marker = name.lower() + '=${' + name + ':-' + fallback + '}'
                if marker not in files[BUILD]:
                    raise ValueError('CURRENT_HOST_NODE_EXACT_BUILD_COORDINATES')
                if "'ARG " + name + '=' + value + "'" not in GATE:
                    raise ValueError('CURRENT_HOST_NODE_EXACT_SOURCE_GATE')

        verify(FILES)
        for name, value in coordinates.items():
            for path in (DOCKER, BUILD):
                broken = dict(FILES)
                broken[path] = broken[path].replace(value, 'stale-component-pin')
                with self.subTest(coordinate=name, path=path), self.assertRaises(ValueError):
                    verify(broken)

    def test_nineteen_component_inputs_keep_exact_sha_fetch_and_separate_jdk_stage(self):
        verify_incremental_contract(FILES)
        block = FILES[BUILD].split('    component_assets=(\n', 1)[1].split('    )', 1)[0]
        self.assertEqual([line.strip() for line in block.splitlines()], EXACT_COMPONENT_INPUTS)
        self.assertEqual(len(EXACT_COMPONENT_INPUTS), 19)
        self.assertEqual(len(re.findall(r'^FROM ', FILES[DOCKER], re.M)), 8)
        self.assertIn('FROM scratch AS component_input', FILES[DOCKER])
        final = FILES[DOCKER].rsplit('FROM ${BASE_IMAGE}', 1)[1]
        # The already-flattened base contributes one real layer too.
        self.assertLessEqual(1 + len(re.findall(r'^(RUN|COPY|ADD)\b', final, re.M)), 32)
        docker = FILES[DOCKER]
        helper_start = docker.index('    fetch_release_asset() {')
        helper_end = docker.index('    web_archive=', helper_start)
        callers = docker[:helper_start] + docker[helper_end:]
        fetch_call = r'^\s+(?:fetch-server-component|fetch_release_asset) '
        self.assertEqual(len(re.findall(fetch_call, callers, re.M)), 18)
        self.assertIn('"${release_url%/}/v${version}/${artifact}" "${artifact}" "${archive_sha}"', FILES[DOCKER])
        release_stage = callers.split('FROM ${ARTIFACT_HELPER_IMAGE} AS release_artifacts', 1)[1].split('FROM ${UBUNTU_SECURITY_IMAGE}', 1)[0]
        self.assertEqual(len(re.findall(fetch_call, release_stage, re.M)), 17)
        self.assertEqual(len(re.findall(r'^\s+fetch_release_asset ', release_stage, re.M)), 4)
        self.assertNotIn('curl -fsSL', release_stage + docker[helper_start:helper_end])
        self.assertIn('"catalog-service-${CATALOG_SERVICE_VERSION}-LICENSE.txt" "${CATALOG_SERVICE_LICENSE_SHA256}"', release_stage)
        fetch = (REPO / 'server/artifacts/fetch-server-component.sh').read_text(encoding='utf-8')
        hash_guard = 'printf \'%s  %s\\n\' "$expected" "$output" | sha256sum -c -'
        self.assertEqual(fetch.count(hash_guard), 1)
        self.assertIn('test -f "$input" && test ! -L "$input"', fetch)
        self.assertIn('https://*) ;;', fetch)
        self.assertIn('*) echo \'Unknown component artifact mode\' >&2; exit 2 ;;', fetch)
        for replacement in ('# ' + hash_guard, hash_guard + ' || true', hash_guard + ' || :'):
            source = fetch.replace(hash_guard, replacement)
            pattern = r'(?m)^' + re.escape(hash_guard) + r'$'
            self.assertEqual(len(re.findall(pattern, source)), 0)

    def test_producer_helper_keeps_original_package_metadata_and_legal_boundaries(self):
        source = (REPO / 'server/artifacts/verify-runtime-producer.sh').read_text(encoding='utf-8')
        for marker in (
            'echo "$binary_sha  $output/$type" | sha256sum -c -',
            'test "$(printf \'%s\\n\' "$metadata" | awk \'NR==1 {print $2}\')" = go1.27.5',
            "'CGO_ENABLED=0' 'GOOS=linux' 'GOARCH=amd64' 'GOAMD64=v1'",
            'test ! -s "$duplicates"',
            "if grep -Eq '^[lh]' \"$verbose\"; then",
            'tar --no-same-owner --no-same-permissions --strip-components=1 -xJf "$archive"',
            '[[ "$output" == "/out/$type" && ! -e "$output" ]]',
            'grep -Fx "Release source commit: $commit"',
            'test "$(find "$output/licenses" -type f | wc -l)" -eq 36',
            'test -s "$output/licenses/golang.org/x/net/LICENSE"',
            'test -s "$output/licenses/golang.org/x/crypto/LICENSE"',
            '"$type-PRIVACY.md"',
            'SERVER-PRODUCER-SOURCES.txt',
            'if [[ "${entry##*/}" != "$type" ]]',
        ):
            self.assertIn(marker, source)

    def test_catalog13_runtime_defaults_and_operator_override_boundary(self):
        verify(FILES)
        catalog = {'catalogs': {'pasturestack': {
            'url': 'https://github.com/PastureStack/catalog-templates.git',
            'branch': 'main', 'pinnedCommit': CATALOG_COMMIT,
        }}}
        literal = json.dumps(catalog, separators=(',', ':'))
        for name in ('DEFAULT_CATTLE_CATALOG_URL', 'CATTLE_CATALOG_URL'):
            marker = name + "='" + literal + "'"
            self.assertEqual(FILES[DOCKER].splitlines().count('ENV ' + marker), 1)
            self.assertEqual(FILES[BUILD].count("'" + name + '=' + literal + "'"), 1)
        # Only image defaults change. No startup/configuration/DB mutation is
        # introduced to override a user's explicit catalog setting.
        self.assertNotIn('UPDATE setting', FILES[BUILD])

    def test_freetype_official_deb_and_library_checks_fail_closed(self):
        version = '2.14.2+dfsg-1ubuntu0.2'
        archive_sha = '6d7d532b7d0c57639deb3b228f1f0d786cf5305d613ef7df9ba76c776a0f8373'
        archive_url = 'https://security.ubuntu.com/ubuntu/pool/main/f/freetype/libfreetype6_' + version + '_amd64.deb'
        archive = r'^ADD --checksum=sha256:' + archive_sha + r' \\\n\s+' + re.escape(archive_url) + r' \\\n\s+/tmp/libfreetype6\.deb$'
        hash_guard = 'sha256sum -c /usr/share/pasturestack/security/freetype-runtime.sha256'
        paths = ((DOCKER, 'release_freetype_security_marker'), (BUILD, 'runtime_freetype_security_marker'))

        def check(files):
            self.assertEqual(files[DOCKER].splitlines().count('ARG FREETYPE_PACKAGE_VERSION=' + version), 2)
            self.assertEqual(len(re.findall(archive, files[DOCKER], re.M)), 1)
            self.assertEqual(len(re.findall(r'^FROM ', files[DOCKER], re.M)), 8)
            self.assertIn('FROM scratch AS component_input', files[DOCKER])
            for name, variable in paths:
                for marker in engine_gate_markers(GATE, variable):
                    self.assertIn(marker, files[name])
                source = files[name].replace('\\\n', ' ')
                pipeline = r'(?:^|[;\n])\s*' + re.escape(hash_guard) + r'(?=\s*(?:;|\n|$))'
                self.assertEqual(len(re.findall(pipeline, source)), 1)

        check(FILES)
        for name, variable in paths:
            for marker in engine_gate_markers(GATE, variable):
                with self.subTest(name=name, missing=marker):
                    with self.assertRaises(AssertionError):
                        check(dict(FILES, **{name: FILES[name].replace(marker, 'REMOVED_FREETYPE_CONTRACT')}))
            for replacement in (hash_guard + ' || true', '# ' + hash_guard):
                with self.subTest(name=name, bypass=replacement):
                    with self.assertRaises(AssertionError):
                        check(dict(FILES, **{name: FILES[name].replace(hash_guard, replacement)}))
        for value, stale_value in ((version, '2.14.2+dfsg-1ubuntu0.1'), (archive_sha, '0' * 64)):
            with self.subTest(stale=value):
                with self.assertRaises(AssertionError):
                    check(dict(FILES, **{DOCKER: FILES[DOCKER].replace(value, stale_value)}))

    def test_actual_candidate_gate_and_five_files_agree(self):
        verify(FILES)

    def test_candidate_coordinates_and_pending_rejection_use_actual_pin_predicates(self):
        # Interpret the actual, unchanged shell regex predicates, not a second
        # hardcoded publication predicate. Source agreement is not release PASS.
        # PENDING_WEB0_ARCHIVE_SHA256 is a unit-only negative input, not a component pin.
        resolved = re.fullmatch(r'[0-9a-f]{64}', WEB_SHA) is not None
        patterns = re.findall(r'\[\[ "\$(web_console_(?:commit|artifact_sha256))" =~ ([^ ]+) \]\]', FILES[BUILD])
        self.assertEqual(len(patterns), 2)
        for variable, pattern in patterns:
            default = re.search(r'^' + variable + r'=\$\{[^:}]+:-([^}]+)\}$', FILES[BUILD], re.M).group(1)
            expected_valid = resolved if variable.endswith('artifact_sha256') else re.fullmatch(r'[0-9a-f]{40}', WEB_SOURCE) is not None
            self.assertEqual(re.fullmatch(pattern, default) is not None, expected_valid)
            self.assertIsNone(re.fullmatch(pattern, 'PENDING_WEB0_ARCHIVE_SHA256'))
            actual_guard = '[[ "$' + variable + '" =~ ' + pattern + ' ]]'
            self.assertEqual(FILES[BUILD].count(actual_guard), 1)
            self.assertLess(FILES[BUILD].index(actual_guard), FILES[BUILD].index('docker buildx build'))
        prefix = "if ! grep -Eq '^ARG WEB_CONSOLE_ARTIFACT_SHA256="
        actual = prefix + GATE.split(prefix, 1)[1].split('; then', 1)[0]
        gates = re.findall(r"grep -Eq '([^']+)' \"\$(release_dockerfile|build_script)\"", actual)
        self.assertEqual(len(gates), 8)
        paths = dict(release_dockerfile=DOCKER, build_script=BUILD)
        self.assertEqual(all(re.search(pattern, FILES[paths[variable]], re.M) for pattern, variable in gates), resolved)
        for name, old in ((DOCKER, WEB_SHA), (DOCKER, WEB_SOURCE), (BUILD, WEB_SHA), (BUILD, WEB_SOURCE)):
            mutated = dict(FILES)
            mutated[name] = mutated[name].replace(old, 'PENDING_WEB0_ARCHIVE_SHA256')
            self.assertFalse(all(re.search(pattern, mutated[paths[variable]], re.M) for pattern, variable in gates))
        pending = re.search(r"if grep -Eq '([^']+)' \"\$release_dockerfile\" \"\$build_script\"; then\n\s+echo 'SERVER_COMPONENT_RELEASE_COORDINATES_PENDING' >&2\n\s+exit 1\nfi", GATE)
        self.assertIsNotNone(pending)
        self.assertEqual(any(re.search(pending.group(1), FILES[name]) for name in (DOCKER, BUILD)), not resolved)
        self.assertTrue(re.search(pending.group(1), FILES[BUILD].replace(WEB_SHA, 'PENDING_WEB0_ARCHIVE_SHA256')))
        # Direct Docker invocation must also reject a remaining pending default.
        for variable, digits in (('WEB_CONSOLE_ARTIFACT_SHA256', 64), ('WEB_CONSOLE_COMMIT', 40)):
            marker = "printf '%s\\n' \"${" + variable + "}\" | grep -Eq '^[0-9a-f]{" + str(digits) + "}$'; \\\n"
            self.assertEqual(FILES[DOCKER].count(marker), 1)
        artifact_guard = "printf '%s\\n' \"${WEB_CONSOLE_ARTIFACT_SHA256}\" | grep -Eq '^[0-9a-f]{64}$';"
        self.assertLess(FILES[DOCKER].index(artifact_guard), FILES[DOCKER].index('fetch-server-component "${COMPONENT_ARTIFACT_MODE}"'))
        self.assertIn('"${WEB_CONSOLE_ARTIFACT}" "${WEB_CONSOLE_ARTIFACT_SHA256}" "${web_archive}";', FILES[DOCKER])

    def test_web196_archive_sbom_lock_source_and_profile_are_bound_in_both_stages(self):
        fields = {
            'COMMIT': WEB_SOURCE, 'ARTIFACT_SHA256': WEB_SHA,
            'RUNTIME_SBOM_SHA256': WEB_SBOM_SHA, 'LOCK_SHA256': WEB_LOCK_SHA,
        }
        for suffix, value in fields.items():
            with self.subTest(field=suffix):
                marker = 'ARG WEB_CONSOLE_' + suffix + '=' + value
                self.assertEqual(FILES[DOCKER].splitlines().count(marker), 2)
                variable = 'web_console_' + suffix.lower()
                self.assertIn(variable + '=${WEB_CONSOLE_' + suffix + ':-' + value + '}', FILES[BUILD])
                self.assertIn('--build-arg "WEB_CONSOLE_' + suffix + '=${' + variable + '}"', FILES[BUILD])
        for marker in (
            '--lock-sha256 "${WEB_CONSOLE_LOCK_SHA256}" --archive "${web_archive}"',
            '--webmcp-ceiling enabled;',
            'install -m 0644 "${web_sbom}" /out/runtime-licenses/web-console/runtime.cdx.json;',
            'echo "${WEB_CONSOLE_RUNTIME_SBOM_SHA256}  /usr/share/licenses/pasturestack/web-console/runtime.cdx.json" | sha256sum -c -;',
        ):
            self.assertIn(marker, FILES[DOCKER])
            self.assertIn(marker, GATE)
        self.assertIn('"$web_console_runtime_sbom_artifact|$web_console_runtime_sbom_sha256"', FILES[BUILD])

    def test_catalog_both_stages_build_defaults_and_pending_reject(self):
        verify(FILES)
        for upper, lower, value in CATALOG_FIELDS:
            marker = 'ARG CATALOG_SERVICE_' + upper + '=' + value
            for occurrence in (0, 1):
                with self.subTest(field=upper, stage=occurrence):
                    lines = FILES[DOCKER].splitlines()
                    places = [i for i, line in enumerate(lines) if line == marker]
                    lines[places[occurrence]] = marker.rsplit('=', 1)[0] + '=PENDING_OFFICIAL_SOURCE'
                    files = dict(FILES, **{DOCKER: '\n'.join(lines)})
                    with self.assertRaisesRegex(AssertionError, 'CURRENT_CATALOG_STAGE_PIN_MISMATCH'):
                        verify(files)
            code = 'SERVER_INCREMENTAL_CATALOG_BUILD_' + upper + '_MISSING'
            build_marker = EXPECTED[code][1]
            for invalid in ('PENDING_OFFICIAL_SOURCE', '0' * len(value)):
                files = dict(FILES)
                files[BUILD] = files[BUILD].replace(build_marker, build_marker.replace(value, invalid))
                with self.assertRaisesRegex(AssertionError, code):
                    verify(files)
            if upper == 'VERSION':
                continue
            pattern = '^[0-9a-f]{' + ('40' if upper == 'COMMIT' else '64') + '}$'
            actual_guard = '[[ "$catalog_service_' + lower + '" =~ ' + pattern + ' ]]'
            self.assertEqual(FILES[BUILD].count(actual_guard), 1)
            self.assertLess(FILES[BUILD].index(actual_guard), FILES[BUILD].index('docker buildx build'))
            self.assertIsNotNone(re.fullmatch(pattern, value))
            self.assertIsNone(re.fullmatch(pattern, 'PENDING_OFFICIAL_SOURCE'))
        self.assertEqual(len(re.findall(r'^FROM ', FILES[DOCKER], re.M)), 8)
        self.assertIn('FROM scratch AS component_input', FILES[DOCKER])
        self.assertIn('SERVER_COMPONENT_RELEASE_COORDINATES_PENDING', GATE)
        self.assertIn('PENDING_OFFICIAL_(SOURCE|ARCHIVE|BINARY|SQLITE_BINARY)', GATE)

    def test_catalog_original_download_vcs_wrapper_license_and_runtime_guards_reject(self):
        for variable, name in (('catalog_release_marker', DOCKER), ('catalog_build_marker', BUILD)):
            for marker in engine_gate_markers(GATE, variable):
                with self.subTest(name=name, marker=marker):
                    files = dict(FILES)
                    files[name] = files[name].replace(marker, 'REMOVED_CATALOG_CONTRACT')
                    with self.assertRaisesRegex(AssertionError, 'CURRENT_CATALOG_FLOW_MISMATCH'):
                        verify(files)
                if marker.startswith('echo ') and '| sha256sum -c -' in marker:
                    files = dict(FILES)
                    files[name] = files[name].replace(marker, marker + ' || true')
                    with self.assertRaisesRegex(AssertionError, 'CURRENT_CATALOG_HASH_BYPASS'):
                        verify(files)
        self.assertNotIn('eb3d7b5485466acbd81f2b496f595ab637d2792e268206b27d99e793bdb67549', FILES[DOCKER])

    def test_published_508_compatibility_matches_actual_document(self):
        self.assertIn(PUBLISHED_508, FILES[COMPATIBILITY].splitlines())
        self.assertNotIn(STALE_508_CANDIDATE, FILES[COMPATIBILITY])
        self.assertIn("require_marker COMPATIBILITY.md '" + PUBLISHED_508 + "'", GATE)
        self.assertIn("require_marker COMPATIBILITY.md '" + PUBLISHED_508 + "'", previous_gate())
        verify(FILES)

    def test_missing_stale_candidate_or_wrong_web_compatibility_rejected(self):
        for marker in ('', STALE_508_CANDIDATE, PUBLISHED_508.replace('1.6.171', '1.6.170')):
            with self.subTest(marker=marker):
                files = dict(FILES)
                files[COMPATIBILITY] = files[COMPATIBILITY].replace(PUBLISHED_508, marker)
                with self.assertRaisesRegex(AssertionError, COMPATIBILITY_CODE):
                    verify(files)

    def test_stale_508_candidate_gate_rejected_even_with_current_document(self):
        stale_gate = GATE.replace("'" + PUBLISHED_508 + "'", "'" + STALE_508_CANDIDATE + "'")
        self.assertNotEqual(stale_gate, GATE)
        with self.assertRaisesRegex(AssertionError, 'CURRENT_GATE_PIN_MISMATCH'):
            verify(FILES, stale_gate)

    def test_previous_gate_and_each_old_component_pin_rejected(self):
        with self.assertRaisesRegex(AssertionError, 'CURRENT_GATE_PIN_MISMATCH'):
            verify(FILES, previous_gate())
        for code, (name, marker) in EXPECTED.items():
            if stale(marker) == marker:
                continue  # The native read-field guard is unchanged.
            with self.subTest(code=code):
                stale_marker = stale(marker)
                self.assertNotEqual(marker, stale_marker)
                files = dict(FILES)
                files[name] = files[name].replace(marker, stale_marker)
                with self.assertRaisesRegex(AssertionError, code):
                    verify(files)

    def test_previous_server566_engine367_web206_component_pins_cannot_mix(self):
        previous = {
            'v1.6.619': 'v1.6.566', '1.6.255': '1.6.206', '0.183.402': '0.183.367',
            ENGINE_SHA: '4435aec3508fafeb1b1d88f455b7cef815c026957820b9127a391728130aa86c',
            ENGINE_SOURCE: '7cdacb4aad8cfbee3db239bb602a6a047da31fcf',
            WEB_SHA: 'c385bd89cb9458650259a9fc46baa5a46e60dd6a67fd116a3ed13bcf372a2075',
            WEB_SOURCE: 'd890c430f5c6e72578b1585d1ccc11103bc47bfe',
            WEB_SBOM_SHA: '739605323ad748e31fbdc881726805e9fd23c553e45247906542acd8cf0fdc05',
            WEB_LOCK_SHA: '2d244fa205fbf69ed9e7d2f2319e5e63487cc1cb910244a516367f9be0b094f1',
        }
        controls = [(code, name, marker) for code, (name, marker) in EXPECTED.items()]
        controls.extend((code, name, marker) for code, (name, _, markers) in ENGINE_EXPECTED.items()
                        for marker in markers)
        checked = 0
        for code, name, marker in controls:
            stale_marker = marker
            for current, old in previous.items():
                stale_marker = stale_marker.replace(current, old)
            if stale_marker == marker:
                continue
            checked += 1
            with self.subTest(code=code, source=name, marker=marker):
                files = dict(FILES)
                files[name] = files[name].replace(marker, stale_marker)
                with self.assertRaisesRegex(AssertionError, code):
                    verify(files)
        self.assertGreater(checked, 0)

    def test_each_old_engine_coordinate_rejected(self):
        checked = 0
        for code, (name, _, markers) in ENGINE_EXPECTED.items():
            for marker in markers:
                if stale_engine(marker) == marker:
                    continue
                checked += 1
                with self.subTest(name=name, marker=marker):
                    files = dict(FILES)
                    files[name] = files[name].replace(marker, stale_engine(marker))
                    with self.assertRaisesRegex(AssertionError, code):
                        verify(files)
        self.assertGreater(checked, 0)

    def test_previous_engine383_unknown_and_missing_coordinates_rejected(self):
        controls = (
            ('previous383', {'0.183.402': '0.183.383',
                             ENGINE_SHA: 'c1ce37023c9ad6fa648f198189bf9fe0ca087dbd0e15b2b54caf9cfe30f82f9b',
                             ENGINE_SOURCE: '63c6a19c1d03172297c400ab3ad98bde3ed0da08'}),
            ('unknown', {'0.183.402': '0.183.999',
                         ENGINE_SHA: '0' * 64, ENGINE_SOURCE: '0' * 40}),
            ('missing', {'0.183.402': '', ENGINE_SHA: '', ENGINE_SOURCE: ''}),
        )
        for label, coordinates in controls:
            checked = 0
            for code, (name, _, markers) in ENGINE_EXPECTED.items():
                for marker in markers:
                    replacement = marker
                    for current, rejected in coordinates.items():
                        replacement = replacement.replace(current, rejected)
                    if replacement == marker:
                        continue
                    if label == 'missing':
                        replacement = ''
                    checked += 1
                    with self.subTest(control=label, name=name, marker=marker):
                        files = dict(FILES)
                        self.assertIn(marker, files[name])
                        files[name] = files[name].replace(marker, replacement)
                        with self.assertRaisesRegex(AssertionError, code):
                            verify(files)
            self.assertEqual(7, checked)

    def test_historical_engine340_cannot_be_packaged(self):
        old = {'0.183.402': '0.183.340',
               ENGINE_SHA: '5e5a1b908b43bf3824fc3bb2108bd661cd5199ce9bcfd187e0b18b5608a38cea',
               ENGINE_SOURCE: 'ff0a41e7676211043eb4f755a306a9e2a19abee1'}
        checked = 0
        for code, (name, _, markers) in ENGINE_EXPECTED.items():
            for marker in markers:
                previous = marker
                for current, stale_value in old.items():
                    previous = previous.replace(current, stale_value)
                if previous == marker:
                    continue
                checked += 1
                with self.subTest(name=name, marker=marker):
                    files = dict(FILES)
                    files[name] = files[name].replace(marker, previous)
                    with self.assertRaisesRegex(AssertionError, code):
                        verify(files)
        self.assertGreater(checked, 0)

    def test_engine352_actual_war_producer_and_previous351_350_boundary(self):
        candidate = (REPO / 'server/build-component-candidate.sh').read_text(encoding='utf-8')
        self.assertIn('export SERVER_RELEASE_TAG=${SERVER_RELEASE_TAG:-v1.6.619}', candidate)
        self.assertIn('export ORCHESTRATION_ENGINE_RELEASE_TAG=${ORCHESTRATION_ENGINE_RELEASE_TAG:-v0.183.402}', candidate)
        for old in (
            {'0.183.402': '0.183.351',
             ENGINE_SHA: 'efd0e826364c551f782b281f081d53cadb48faa7d5c37c2f101e6f9c7d7f9ea6',
             ENGINE_SOURCE: '1befd83278618f9a5b7cdaf96522004dd89918ba'},
            {'0.183.402': '0.183.350',
             ENGINE_SHA: '637ddaa42cd93c019b4d0813d7053b71dc42797a7f3ac2aa4b10fcc7e304cb31',
             ENGINE_SOURCE: '9c884710e5ea3d4136d80a870d9de9485674f3c3'},
            {ENGINE_SOURCE: '109f2623f00ca3a3a9079414a0f0f8bd23cd1eb2'},
        ):
            checked = 0
            for code, (name, _, markers) in ENGINE_EXPECTED.items():
                for marker in markers:
                    previous = marker
                    for current, prior in old.items():
                        previous = previous.replace(current, prior)
                    if previous == marker:
                        continue
                    checked += 1
                    with self.subTest(name=name, marker=marker, previous=previous):
                        files = dict(FILES)
                        files[name] = files[name].replace(marker, previous)
                        with self.assertRaisesRegex(AssertionError, code):
                            verify(files)
            self.assertGreater(checked, 0)


    def test_immediately_previous_engine341_cannot_be_packaged(self):
        old = {'0.183.402': '0.183.341',
               ENGINE_SHA: '3ede1ad28b7a7e0754c4c953bd486162f7ffe0b2f76ce384ec485632af6b8e6d',
               ENGINE_SOURCE: 'b245cf778479445ded0786d3898b03fea153212e'}
        checked = 0
        for code, (name, _, markers) in ENGINE_EXPECTED.items():
            for marker in markers:
                previous = marker
                for current, stale_value in old.items():
                    previous = previous.replace(current, stale_value)
                if previous == marker:
                    continue
                checked += 1
                with self.subTest(name=name, marker=marker):
                    files = dict(FILES)
                    files[name] = files[name].replace(marker, previous)
                    with self.assertRaisesRegex(AssertionError, code):
                        verify(files)
        self.assertGreater(checked, 0)


    def test_immediately_previous_engine342_cannot_be_packaged(self):
        old = {'0.183.402': '0.183.342',
               ENGINE_SHA: '3533f247392795329c92516a7966510aafbe81a52e3f922e5ec657a2071363b5',
               ENGINE_SOURCE: 'ddae4bb8e12806f70816f5782cd999eccd0f2ce6'}
        checked = 0
        for code, (name, _, markers) in ENGINE_EXPECTED.items():
            for marker in markers:
                previous = marker
                for current, stale_value in old.items():
                    previous = previous.replace(current, stale_value)
                if previous == marker:
                    continue
                checked += 1
                with self.subTest(name=name, marker=marker):
                    files = dict(FILES)
                    files[name] = files[name].replace(marker, previous)
                    with self.assertRaisesRegex(AssertionError, code):
                        verify(files)
        self.assertGreater(checked, 0)


    def test_immediately_previous_engine343_cannot_be_packaged(self):
        old = {'0.183.402': '0.183.343',
               ENGINE_SHA: 'b29c0057f96dbae38bfe2c663c63bbe4c8b5c755b3090f39414aa51f9813025f',
               ENGINE_SOURCE: '5aa9d8978c75a7fe63330453c399a92716d88568'}
        checked = 0
        for code, (name, _, markers) in ENGINE_EXPECTED.items():
            for marker in markers:
                previous = marker
                for current, stale_value in old.items():
                    previous = previous.replace(current, stale_value)
                if previous == marker:
                    continue
                checked += 1
                with self.subTest(name=name, marker=marker):
                    files = dict(FILES)
                    files[name] = files[name].replace(marker, previous)
                    with self.assertRaisesRegex(AssertionError, code):
                        verify(files)
        self.assertGreater(checked, 0)


    def test_immediately_previous_engine344_cannot_be_packaged(self):
        old = {'0.183.402': '0.183.344',
               ENGINE_SHA: 'ffafa4700156b74ec11bcae1b830738e49943f1a3b8b0565895ed6d7726eebf1',
               ENGINE_SOURCE: '72c42e6f2000301fe03ffd2442fb9ee89aee120c'}
        checked = 0
        for code, (name, _, markers) in ENGINE_EXPECTED.items():
            for marker in markers:
                previous = marker
                for current, stale_value in old.items():
                    previous = previous.replace(current, stale_value)
                if previous == marker:
                    continue
                checked += 1
                with self.subTest(name=name, marker=marker):
                    files = dict(FILES)
                    files[name] = files[name].replace(marker, previous)
                    with self.assertRaisesRegex(AssertionError, code):
                        verify(files)
        self.assertGreater(checked, 0)

    def test_immediately_previous_engine345_cannot_be_packaged(self):
        old = {'0.183.402': '0.183.345',
               ENGINE_SHA: '780263c4a884527fa80a28b998ad4bda88b9ad6002a687f9f074602ecad46e62',
               ENGINE_SOURCE: 'd27d4ac73fa05ae43b9ae0c32875780e8a3765b1'}
        checked = 0
        for code, (name, _, markers) in ENGINE_EXPECTED.items():
            for marker in markers:
                previous = marker
                for current, stale_value in old.items():
                    previous = previous.replace(current, stale_value)
                if previous == marker:
                    continue
                checked += 1
                with self.subTest(name=name, marker=marker):
                    files = dict(FILES)
                    files[name] = files[name].replace(marker, previous)
                    with self.assertRaisesRegex(AssertionError, code):
                        verify(files)
        self.assertGreater(checked, 0)

    def test_immediately_previous_engine346_cannot_be_packaged(self):
        old = {'0.183.402': '0.183.346',
               ENGINE_SHA: '9deeda5758b7f04135441a203092dd0308d90b65d25037b62ef4f9361d3cf806',
               ENGINE_SOURCE: 'e250e4a17958216c30c1f5d0d31f7b6418a968d5'}
        checked = 0
        for code, (name, _, markers) in ENGINE_EXPECTED.items():
            for marker in markers:
                previous = marker
                for current, stale_value in old.items():
                    previous = previous.replace(current, stale_value)
                if previous == marker:
                    continue
                checked += 1
                with self.subTest(name=name, marker=marker):
                    files = dict(FILES)
                    files[name] = files[name].replace(marker, previous)
                    with self.assertRaisesRegex(AssertionError, code):
                        verify(files)
        self.assertGreater(checked, 0)

    def test_previous_fixture_rejects_stale_web179_pins(self):
        gate = previous_gate()
        for code, (_, marker) in EXPECTED.items():
            if 'WEB_CONSOLE' in code:
                self.assertIn(marker, GATE)
                self.assertIn(stale(marker), gate)
        for _, variable, markers in ENGINE_EXPECTED.values():
            declared = engine_gate_markers(gate, variable)
            self.assertEqual(declared, engine_gate_markers(GATE, variable))
            for marker in markers:
                self.assertIn(marker, declared)

    def test_native_read_field_guard_fails_closed(self):
        for code in ('SERVER_VOLUME_NATIVE_READ_ONLY_BUILD_GATE_MISSING',
                     'SERVER_VOLUME_NATIVE_READ_ONLY_RUNTIME_GATE_MISSING'):
            name, marker = EXPECTED[code]
            for mutation in ('missing', 'writable', 'wrong-field', 'bypass', 'wrong-source'):
                with self.subTest(name=name, mutation=mutation):
                    files = dict(FILES)
                    if mutation == 'missing':
                        replacement = 'true'
                    elif mutation == 'writable':
                        replacement = marker.replace('"r"', '"cru"').replace(r'\"r\"', r'\"cru\"')
                    elif mutation == 'wrong-field':
                        replacement = marker.replace('volume.isNative', 'volume.isHostPath')
                    elif mutation == 'bypass':
                        replacement = marker + ' || true'
                    else:
                        replacement = marker
                        files[name] = files[name].replace('schema/user/user-auth.json', 'schema/base/volume.json')
                    files[name] = files[name].replace(marker, replacement)
                    with self.assertRaisesRegex(AssertionError, code):
                        verify(files)
            with self.subTest(name=name, mutation='gate-missing'):
                with self.assertRaisesRegex(AssertionError, 'CURRENT_GATE_PIN_MISMATCH'):
                    verify(FILES, GATE.replace(code, code + '_REMOVED'))

    def test_create_response_order_packaged_markers_fail_closed(self):
        for code in CREATE_RESPONSE_CODES:
            name, marker = EXPECTED[code]
            for mutation in ('missing', 'bypass', 'wrong-source', 'comment-only'):
                with self.subTest(code=code, mutation=mutation):
                    files = dict(FILES)
                    replacement = {
                        'missing': 'true',
                        'bypass': marker + ' || true',
                        'wrong-source': marker.replace('/assets/*.js', '/translations/*.json'),
                        'comment-only': '# ' + marker,
                    }[mutation]
                    files[name] = files[name].replace(marker, replacement)
                    with self.assertRaisesRegex(AssertionError, code):
                        verify(files)
            with self.subTest(code=code, mutation='gate-missing'):
                with self.assertRaisesRegex(AssertionError, 'CURRENT_GATE_PIN_MISMATCH'):
                    verify(FILES, GATE.replace(code, code + '_REMOVED'))

    def test_old_vex_or_vendor_release_rejected(self):
        for name, key, value in ((VEX, '@id', 'https://github.com/PastureStack/server/security/openvex/v1.6.515'),
                                 (VENDOR, 'release', 'v1.6.508')):
            with self.subTest(name=name):
                files = dict(FILES)
                data = json.loads(files[name])
                data[key] = value
                files[name] = json.dumps(data)
                with self.assertRaisesRegex(AssertionError, 'CURRENT_.*_RELEASE_MISMATCH'):
                    verify(files)

    def test_previous_pin_fixture_keeps_versioned_historical_markers(self):
        for marker in (
            "require_marker docs/releases/server-1.6.501.md '# Server v1.6.501'",
            "require_marker docs/releases/server-1.6.501.md 'No migration or runtime patch is required.'",
            "require_marker COMPATIBILITY.md 'Server `v1.6.501` packages Web Console `1.6.165`'",
        ):
            self.assertIn(marker, GATE)
            self.assertIn(marker, previous_gate())
        self.assertNotRegex(GATE, r"require_marker README\.md '## v[0-9]")

    def test_proxy_binary_readback_uses_the_verified_component_parameter(self):
        for field, value in (
            ('COMMIT', '76037d7a12335577140a75f0fbab387aebdfec28'),
            ('ARCHIVE_SHA256', 'b9e9f047974ea3e54fc6df5828570440f2c381ae551db3cc5723b52ce564448a'),
            ('BINARY_SHA256', 'd004f097f171946c758b6108e1755aa8f0bd02bc4ad451ace9d7ed41a2af3dbb'),
        ):
            docker_marker = 'ARG WEBSOCKET_PROXY_' + field + '=' + value
            build_marker = 'websocket_proxy_' + field.lower() + '=${WEBSOCKET_PROXY_' + field + ':-' + value + '}'
            self.assertEqual(2, FILES[DOCKER].count(docker_marker))
            self.assertIn(build_marker, FILES[BUILD])
            self.assertIn(docker_marker, GATE)
            self.assertIn(build_marker, GATE)
        markers = (
            'PASTURESTACK_WEBSOCKET_PROXY_BINARY_SHA256="${websocket_proxy_binary_sha256}"',
            'echo "${PASTURESTACK_WEBSOCKET_PROXY_BINARY_SHA256}  /usr/bin/websocket-proxy.real" | sha256sum -c -',
        )
        for marker in markers:
            self.assertIn(marker, FILES[BUILD])
            self.assertIn(marker, GATE)
        self.assertNotRegex(FILES[BUILD], r'(?m)^[0-9a-f]{64}  /usr/bin/websocket-proxy[.]real$')

    def test_govc_fixed_dependency_and_binary_readback_use_formal_pins(self):
        for upper, lower, value in (
            ('VSPHERE_CLI_BUNDLE_VERSION', 'vsphere_cli_bundle_version', '0.55.6'),
            ('VSPHERE_CLI_BUNDLE_COMMIT', 'vsphere_cli_bundle_commit', 'c62f5d53e9d6b870a595326d99a0a808a9f52872'),
            ('VSPHERE_CLI_BUNDLE_ARCHIVE_SHA256', 'vsphere_cli_bundle_archive_sha256', 'a00764952a3ac4d707aba104673cb44b71f09b881e391473f260540e79785b1e'),
            ('GOVC_BINARY_SHA256', 'govc_binary_sha256', '585ba65bbbabbb10c2d643a05ac0af3481f52d98e8db9fc5e38de7e8d2167289'),
        ):
            docker_marker = 'ARG ' + upper + '=' + value
            build_marker = lower + '=${' + upper + ':-' + value + '}'
            self.assertEqual(1 if upper.endswith('_COMMIT') else 2, FILES[DOCKER].count(docker_marker))
            self.assertIn(build_marker, FILES[BUILD])
            self.assertIn(docker_marker, GATE)
            self.assertIn(build_marker, GATE)
        for marker in (
            'echo "${PASTURESTACK_GOVC_BINARY_SHA256}  /usr/bin/govc" | sha256sum -c -',
            'test "$(/usr/bin/govc version)" = "govc ${PASTURESTACK_VSPHERE_CLI_BUNDLE_VERSION}"',
            'Security dependency: golang.org/x/text v0.41.0',
        ):
            self.assertIn(marker, FILES[BUILD])
            self.assertIn(marker, GATE)
        self.assertNotRegex(FILES[BUILD], r'(?m)^[0-9a-f]{64}  /usr/bin/govc$')
        self.assertIn('Dependency-only override: govc/go.mod and govc/go.sum; upstream Go source unchanged', FILES[DOCKER])

    def test_current_readme_keeps_install_and_upgrade_contract(self):
        block = GATE.split('for current_readme_marker in ', 1)[1].split('; do', 1)[0]
        markers = shlex.split(block.replace('\\\n', ' '))
        for marker in ('## Quick start', '## Upgrade and rollback',
                       '[upgrade guide](docs/upgrades/README.md)',
                       'Do not replace existing volumes with new empty ones or run `docker compose down -v`.',
                       'rollback may require restoring matching data', '[release notes](docs/releases)'):
            self.assertIn(marker, markers)
        readme = (REPO / 'README.md').read_text(encoding='utf-8')
        for marker in markers:
            self.assertIn(marker, readme)

    def test_runtime_agent_archives_are_readable_without_root(self):
        # Local build inputs may be 0600. Never inherit that mode in the runtime image.
        packages = {
            'host-api.tar.gz': 'host-api-${HOST_API_VERSION}.tar.gz',
            'node-agent.tar.gz': 'node-agent-${NODE_AGENT_VERSION}.tar.gz',
            'node-agent-windows.zip': 'node-agent-${NODE_AGENT_VERSION}-windows-amd64.zip',
            'per-host-subnet.zip': 'per-host-subnet-${PER_HOST_SUBNET_VERSION}-windows-amd64.zip',
            'machine-driver-bundle.tar.xz': 'machine-driver-bundle-${MACHINE_DRIVER_BUNDLE_VERSION}-linux-amd64.tar.xz',
        }
        expected = ['COPY --from=release_artifacts --chown=0:0 --chmod=0644 /out/'
                    + src + ' /usr/share/cattle/artifacts/' + dst for src, dst in packages.items()]
        recipe = FILES[DOCKER]
        self.assertCountEqual(expected, [line for line in recipe.splitlines()
                                         if line.startswith('COPY ') and ' /usr/share/cattle/artifacts/' in line])
        check = recipe.split('setpriv --reuid=10001 --regid=10001 --clear-groups sh -ec ', 1)[1].split('; \\\n', 1)[0]
        for marker in ('test -r "$f"', 'test ! -w "$f"', 'test ! -x "$f"'):
            self.assertIn(marker, check)
        for dst in packages.values():
            self.assertIn('"' + dst + '"', check)

    def test_machine_actual_binary_package_and_retired_boundary_are_verified(self):
        for name, value in (
            ('MACHINE_DRIVER_BUNDLE_VERSION', '0.16.9'),
            ('MACHINE_DRIVER_BUNDLE_COMMIT', '868a6d51c65bb465661f534e553ce5f4fdc4146d'),
            ('MACHINE_DRIVER_BUNDLE_ARCHIVE_SHA256', '883cab5bf34859657937d88864cf6bc89257f0b46f79cbc687b6fc6147827b57'),
            ('MACHINE_DRIVER_BINARY_SHA256', 'cafc1dc2ff33c7f55ff4336bd34b4c650ed9789b86ad3b6798daf7ca4f7560aa'),
            ('PACKET_DRIVER_BINARY_SHA256', '6a28c7ad30b14cd99760d452805b2dd70c8f5e9ba9660aa7c2e9c7d40b553e58'),
        ):
            self.assertEqual(2, FILES[DOCKER].count('ARG ' + name + '=' + value))
            self.assertIn(name.lower() + '=${' + name + ':-' + value + '}', FILES[BUILD])
            self.assertIn('--build-arg "' + name + '=${' + name.lower() + '}"', FILES[BUILD])
        helper = (REPO / 'server/artifacts/verify-machine-driver-bundle.sh').read_text(encoding='utf-8')
        self.assertIn('LC_ALL=C sort "$listing" | cmp "$expected" -', helper)
        self.assertIn("if grep -Eq '^[^-]' \"$verbose\"; then", helper)
        self.assertIn('PACKET_DRIVER_NEW_INSTALL_DEFAULT=false', helper)
        self.assertIn('preserve-for-rollback', helper)
        self.assertIn('COPY --from=release_artifacts --chown=0:0 --chmod=0644 /out/machine-driver-bundle.tar.xz', FILES[DOCKER])
        self.assertIn('ENV DEFAULT_CATTLE_SERVICE_PACKAGE_DOCKER_MACHINE_URL=', FILES[DOCKER])
        self.assertNotIn("printf 'export DEFAULT_CATTLE_SERVICE_PACKAGE_DOCKER_MACHINE_URL=", FILES[DOCKER])
        self.assertNotRegex(FILES[DOCKER], r'(?m)^ENV CATTLE_SERVICE_PACKAGE_DOCKER_MACHINE_URL=')

    def test_current_readme_status_specific_prose_does_not_block_publication_transition(self):
        common = GATE.split('for current_readme_marker in ', 1)[1].split('; do', 1)[0]
        self.assertNotIn('candidate', common)
        self.assertNotIn('v1.6.619', common)
        self.assertIn("grep -Fqi 'keep all three named volumes' README.md", GATE)
        status = GATE.split('# The earlier install proof validates the actual candidate/published body and identities.\n', 1)[1]
        candidate, published = status.split('elif ', 1)
        published = published.split('else\n', 1)[0]
        self.assertIn('run them only after its official release', candidate)
        self.assertIn('This candidate is not yet available', candidate)
        self.assertIn('SERVER_CURRENT_PUBLISHED_README_MISSING', published)
        self.assertNotIn('candidate', published)
        self.assertNotIn('v1.6.619', published)

    def test_actual_package_gate_keeps_bootstrap_separate_from_current_runtime(self):
        block='for fixed_package_gate in '+GATE.split('for fixed_package_gate in ',1)[1].split('\ndone',1)[0]+'\ndone\n'
        shell=shutil.which('sh' if os.name=='nt' else 'bash')
        self.assertIsNotNone(shell)
        with tempfile.TemporaryDirectory() as directory:
            root=pathlib.Path(directory)
            (root/'server/security').mkdir(parents=True)
            (root/'server/security/ubuntu-security-packages.lock').write_bytes((REPO/'server/security/ubuntu-security-packages.lock').read_bytes())
            (root/'bootstrap').write_bytes((REPO/'server/Dockerfile.api-explorer-patch').read_bytes())
            script=root/'probe.sh'
            script.write_text('set -euo pipefail\ndockerfile=bootstrap\nbuild_script=runtime\nrequire_marker() { grep -F -- "$2" "$1" >/dev/null || { printf "Missing fixture marker: %s\\n" "$2" >&2; return 1; }; }\n'+block,encoding='utf-8',newline='\n')
            for stale in (False,True):
                runtime=FILES[BUILD]
                if stale:runtime=runtime.replace('version_at_least bsdutils 1:2.41.3-3ubuntu2.4','version_at_least bsdutils 1:2.41.3-3ubuntu2.2')
                (root/'runtime').write_text(runtime,encoding='utf-8')
                result=subprocess.run([shell,script.resolve().as_posix()],cwd=root,capture_output=True)
                self.assertEqual(result.returncode==0,not stale,result.stderr.decode())


class OfficialRsyncContract(unittest.TestCase):
    def test_official_package_and_native_compatibility_are_bound(self):
        lock=json.loads((REPO/'server/security/ubuntu-backports/rsync/official-package.json').read_text())
        version='3.5.2+ds1-2ubuntu0.26.04.1'
        digest='f0b63929b4ced9790fc764d501f42956f0129aa624b83de487be54e3e6ad037e'
        self.assertEqual(lock['Version'],version);self.assertEqual(lock['SHA256'],digest)
        self.assertEqual(lock['Architecture'],'amd64');self.assertTrue(lock['signatureVerified'])
        stage=FILES[DOCKER].split(' AS rsync_security_package',1)[1].split('FROM ${UBUNTU_SECURITY_IMAGE} AS runtime_security_packages',1)[0]
        self.assertIn('ADD --checksum=sha256:'+digest,stage)
        self.assertEqual('https://security.ubuntu.com/ubuntu/'+lock['Filename'],lock['DownloadUrl'])
        self.assertIn(lock['DownloadUrl'],stage)
        # The throwaway harness uses authenticated official mirrors; only the
        # exact already-reviewed rsync package leaves it, never its dependencies.
        self.assertIn('URIs: https://archive.ubuntu.com/ubuntu',stage)
        self.assertIn('URIs: https://security.ubuntu.com/ubuntu',stage)
        self.assertIn('Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg',stage)
        self.assertIn('apt-cache show "rsync=$version"',stage)
        self.assertIn("grep -Fx 'SHA256: "+digest+"'",stage)
        self.assertNotIn('dpkg-buildpackage',stage);self.assertNotIn('build-dep',stage)
        verifier=(REPO/'server/security/ubuntu-backports/rsync/verify-rsync-runtime.sh').read_text()
        self.assertIn('expected_version='+version,verifier)
        self.assertIn('for protocol in default 31;',verifier)
        self.assertIn('for direction in new-to-old old-to-new;',verifier)
        self.assertIn('verify-rsync-runtime.sh /tmp/pasturestack-rsync-previous',FILES[DOCKER])

if __name__ == '__main__':
    unittest.main(verbosity=2)
