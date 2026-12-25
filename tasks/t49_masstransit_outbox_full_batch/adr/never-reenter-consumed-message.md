# Resume outbox delivery without re-entering the consumer
Status: Accepted

After the inbox persists consumption of an input message, retry that input by resuming its outbox delivery. The consumer may have external effects in addition to stored output. A full delivery page, restored sequence checkpoint or transient transport error must never cause another call to the consumer for the consumed input.
