# Finish each receiver's buffered sequence before reporting closure

Dropping the last sender stops new writes and wakes waiting receivers. Each existing receiver still consumes the values retained for it. A lagging receiver first learns how many values were lost, then resumes at the oldest retained value. Closure becomes visible once that receiver reaches the end of the sequence.

Source: [the module's original Lagging and Closing contracts](https://github.com/tokio-rs/tokio/blob/53cf021b813c61cdeace26e863c89f65f6e92abd/tokio/src/sync/broadcast.rs#L19-L48).
