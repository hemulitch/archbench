# Deduplicate warnings and deprecations across workers

When several Ansible worker processes emit the same warning or deprecation
notice, users see one copy from each worker. Emit each distinct warning and
deprecation notice once per playbook run. Distinct messages must still appear.
