# Apply module defaults when gathering facts

A playbook can use `module_defaults` to configure the `setup` module, but
an explicit `gather_facts` task can ignore those options. A localhost play
that sets `gather_subset` for `ansible.builtin.setup` should gather the
requested subset when that module is selected for fact collection.
