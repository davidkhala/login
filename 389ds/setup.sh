#!/usr/bin/env bash
set -e
up() {
	podman compose --env-file .env up -d
}
test() {
	local container=${1:-"389ds"}
	# interactive $DS_DM_PASSWORD password
	podman exec -it "$container" ldapsearch -x -LLL -H ldap://localhost:3389 -D "cn=Directory Manager" -W -b "cn=config" -s base nsslapd-rootdn nsslapd-port
}
$@
