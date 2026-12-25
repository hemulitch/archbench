/*
 * Copyright Debezium Authors.
 *
 * Licensed under the Apache Software License version 2.0, available at http://www.apache.org/licenses/LICENSE-2.0
 */
package io.debezium.connector.postgresql.junit;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.time.Instant;

import org.junit.jupiter.api.Test;

import io.debezium.DebeziumException;
import io.debezium.connector.postgresql.connection.Lsn;
import io.debezium.connector.postgresql.connection.ReplicationMessage;
import io.debezium.connector.postgresql.connection.TransactionMessage;
import io.debezium.connector.postgresql.connection.WalPositionLocator;

class ArchBenchWalDiagnosticsTest {
    @Test
    void reportsTheSelectedPositionAndDistinctPositionCount() {
        var locator = new WalPositionLocator();
        var restart = Lsn.valueOf(100L);
        var begin = new TransactionMessage(ReplicationMessage.Operation.BEGIN, 1L, Instant.EPOCH);
        assertThat(locator.resumeFromLsn(restart, begin)).contains(restart);
        locator.enableFiltering();

        assertThatThrownBy(() -> locator.skipMessage(Lsn.valueOf(200L)))
                .isInstanceOf(DebeziumException.class)
                .hasMessageContaining("restart LSN '" + restart + "'")
                .hasMessageContaining("seen count: 1");
    }
}
