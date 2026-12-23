# Migrate Ironic from retrying to Tenacity

Replace the unmaintained retrying dependency with Tenacity. Update the runtime requirements and migrate Ironic's production call sites so an installation without retrying can still make Glance requests and recover from transient connection failures.
