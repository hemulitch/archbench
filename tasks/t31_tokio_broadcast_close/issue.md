# Report closure after resubscribing to a closed broadcast receiver

Resubscribing to a Tokio broadcast receiver after the last sender has been dropped produces a handle for a channel that cannot send any more messages. The new handle should report `Closed` immediately using `try_recv`. In the same situation its asynchronous `recv` should finish rather than waiting for another sender.
