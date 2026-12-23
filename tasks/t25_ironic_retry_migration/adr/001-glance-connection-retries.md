# Keep the existing Glance retry policy when migrating retry libraries

A failed Glance connection can recover on a subsequent attempt. The Glance adapter handles the retry and translates the connection failure into Ironic's GlanceConnectionFailed error.

Keep the one-second pause between attempts and the retry count configured by `glance.num_retries`. A successful call requires no pause. When retries are exhausted, the original Ironic error remains visible to callers.

Source: [the decorator and docstring on the original Glance adapter](https://github.com/openstack/ironic/blob/71ebba5cf354e3c22991764899d0669dd4be04e6/ironic/common/glance_service/image_service.py#L115-L133) and [the original download regression](https://github.com/openstack/ironic/blob/71ebba5cf354e3c22991764899d0669dd4be04e6/ironic/tests/unit/common/test_glance_service.py#L180-L214).
