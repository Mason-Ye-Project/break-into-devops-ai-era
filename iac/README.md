# Local OpenTofu lab

This configuration writes a synthetic release record to a local generated
directory. It does not authenticate to a cloud, create a public endpoint, or
incur cloud charges.

The evidence run demonstrates the core workflow and drift response:

1. initialize and validate the configuration;
2. review a saved plan;
3. apply the approved plan;
4. alter the managed file outside OpenTofu;
5. observe the non-empty reconciliation plan;
6. apply again and verify that desired state is restored.
