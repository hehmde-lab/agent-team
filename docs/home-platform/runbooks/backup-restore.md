# Backup and restore

The single Raspberry Pi and SSD provide no hardware redundancy. `Retain`, separate directories, and Silo erasure
metadata are not backups.

## Requirements

- Keep at least one encrypted copy on a physically separate device or remote system.
- Create consistent PostgreSQL custom-format dumps for each application and Authentik database with `pg_dump -Fc`; never copy the live PostgreSQL directory as a logical backup. Preserve the separately secured administrator credential, database and role definitions, application credentials and Authentik secret key needed to recreate access.
- Copy Silo objects through its S3 API with `mc mirror`; never copy or edit Silo's internal files while it runs.
- Record the application, database, bucket, timestamp, tool versions, object count, and dump checksum.
- Keep recovery/encryption keys separately from the backup media.
- Test restoration into isolated namespaces at least quarterly and after changing tooling.

## K3s datastore and Secret-encryption recovery

Record the actual datastore type first: single-server K3s commonly uses SQLite, while embedded etcd and external databases require different backup and restore procedures. Follow the [K3s datastore backup guide](https://docs.k3s.io/datastore/backup-restore) for the actual configuration; do not assume an etcd snapshot covers SQLite or application PostgreSQL/Silo data. Capture a consistent datastore recovery point with its matching `/var/lib/rancher/k3s/server/token`, server configuration and `/var/lib/rancher/k3s/server/cred/encryption-config.json`. The token and encryption configuration contain sensitive recovery material: store encrypted off host with restricted access, never print or commit them, and retain the matching key versions for every retained datastore backup. Test restoration in an isolated environment before depending on it.

Fresh installs enable K3s Secret encryption; this protects Kubernetes Secret values in the datastore, not host-root access, mounted Secrets, application data, or plaintext exports and backups. `k3s secrets-encrypt status` reports provider/rotation state but does not prove all historical records were rewritten. For key rotation or an existing installation, take a verified recovery point first and follow the version-specific [K3s encryption procedure](https://docs.k3s.io/cli/secrets-encrypt); do not remove old keys or discard matching recovery material until the documented rotation and isolated restore checks have succeeded. No live encryption, rotation or restore has been verified by this repository change.

## Gugum restore verification

A Gugum recovery test must verify:

- Flyway reports the expected schema version;
- Ukrainian titles and descriptions are byte-preserved;
- database asset records match restored objects and previews;
- signed viewing and downloading work without making the bucket public;
- deleted-memory retention metadata remains correct.

## PostgreSQL backup and restore

The shared `postgres` service contains separate logical databases for applications and Authentik. Back up each database, including Authentik, and protect the dumps and credentials separately from the cluster. A database dump does not contain cluster roles or Kubernetes Secrets. Preserve the database names, role and grant definitions, and recovery-critical Secrets through the approved encrypted backup process. Do not expose passwords in commands or logs.

For a consistent Gugum dump, run `pg_dump -Fc` against `family_service` using a suitably authorized account. If using Windows PowerShell, write the dump inside the PostgreSQL pod and transfer its bytes with `kubectl cp`, rather than piping binary output through the shell. Store the result encrypted off host and remove any temporary pod copy after confirming the transfer. Also back up Authentik's database and its secret key and installation identity; losing those can prevent recovery even if the database is available.

For recovery, restore into an isolated PostgreSQL instance first. Recreate the intended database and restricted application role, then use `pg_restore --exit-on-error` with ownership and grants appropriate to that role. Restore the matching Secrets and Silo objects, start the application, and perform the verification above. Verify Authentik recovery and sign-in separately. Rehearse the precise commands and role ownership before attempting a production restore; the backup and restore procedure has not yet been tested against this PostgreSQL deployment.

Exact automated backup Jobs, retention periods, encryption tooling, and off-host destinations remain to be selected before production use.
