/*
 * SPDX-License-Identifier: Apache-2.0
 *
 * The OpenSearch Contributors require contributions made to
 * this file be licensed under the Apache-2.0 license or a
 * compatible open source license.
 */

/*
 * Licensed to Elasticsearch under one or more contributor
 * license agreements. See the NOTICE file distributed with
 * this work for additional information regarding copyright
 * ownership. Elasticsearch licenses this file to you under
 * the Apache License, Version 2.0 (the "License"); you may
 * not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *    http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing,
 * software distributed under the License is distributed on an
 * "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
 * KIND, either express or implied.  See the License for the
 * specific language governing permissions and limitations
 * under the License.
 */

/*
 * Modifications Copyright OpenSearch Contributors. See
 * GitHub history for details.
 */

package org.opensearch.action.search;

import org.opensearch.search.builder.PointInTimeBuilder;
import org.opensearch.search.builder.SearchSourceBuilder;
import org.opensearch.search.sort.SortBuilders;
import org.opensearch.test.OpenSearchTestCase;

public class ArchBenchCursorOffsetTests extends OpenSearchTestCase {
    public void testAnOffsetAndACursorCannotBothAdvanceThePage() {
        SearchSourceBuilder source = new SearchSourceBuilder().pointInTimeBuilder(new PointInTimeBuilder("pit"))
            .sort(SortBuilders.shardDocSort())
            .searchAfter(new Object[] { 9L });
        SearchRequest request = new SearchRequest().source(source);
        assertNull(request.validate());
        source.from(2);
        var failure = request.validate();
        assertNotNull(failure);
        assertTrue(failure.validationErrors().contains("using [from] is not allowed with [search_after]"));
        source.from(0);
        assertNull(request.validate());

        SearchSourceBuilder ordinarySort = new SearchSourceBuilder().sort("timestamp")
            .searchAfter(new Object[] { 100L });
        SearchRequest withoutPit = new SearchRequest().source(ordinarySort);
        assertNull(withoutPit.validate());
        ordinarySort.from(0);
        assertNull(withoutPit.validate());
        ordinarySort.from(2);
        var ordinaryFailure = withoutPit.validate();
        assertNotNull(ordinaryFailure);
        assertTrue(ordinaryFailure.validationErrors().contains("using [from] is not allowed with [search_after]"));
        assertNull(new SearchRequest().source(new SearchSourceBuilder().sort("timestamp").from(2)).validate());
    }
}
