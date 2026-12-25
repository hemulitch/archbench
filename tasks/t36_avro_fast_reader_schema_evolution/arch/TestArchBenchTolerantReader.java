package org.apache.avro.generic;

import static org.junit.Assert.assertEquals;

import java.io.ByteArrayOutputStream;

import org.apache.avro.Schema;
import org.apache.avro.io.BinaryDecoder;
import org.apache.avro.io.BinaryEncoder;
import org.apache.avro.io.DecoderFactory;
import org.apache.avro.io.EncoderFactory;
import org.junit.Test;

public class TestArchBenchTolerantReader {
  @Test
  public void skipsNewNestedWriterFieldsBetweenKnownValues() throws Exception {
    Schema writer = new Schema.Parser()
        .parse("{\"type\":\"record\",\"name\":\"Item\",\"fields\":[" + "{\"name\":\"id\",\"type\":\"int\"},"
            + "{\"name\":\"metadata\",\"type\":{\"type\":\"record\",\"name\":\"Meta\",\"fields\":["
            + "{\"name\":\"size\",\"type\":\"int\"},{\"name\":\"count\",\"type\":\"int\"}]}},"
            + "{\"name\":\"tail\",\"type\":\"int\"}]}");
    String oldReader = "{\"type\":\"record\",\"name\":\"Item\",\"fields\":["
        + "{\"name\":\"id\",\"type\":\"int\"},{\"name\":\"tail\",\"type\":\"int\"}]}";
    Schema expected = new Schema.Parser().parse(oldReader);
    GenericData data = new GenericData();
    data.setFastReaderEnabled(true);
    GenericDatumReader<GenericRecord> reader = new GenericDatumReader<>(writer, expected, data);

    ByteArrayOutputStream output = new ByteArrayOutputStream();
    BinaryEncoder encoder = EncoderFactory.get().binaryEncoder(output, null);
    for (int id = 1; id <= 3; id++) {
      encoder.writeInt(id);
      encoder.writeInt(100);
      encoder.writeInt(200);
      encoder.writeInt(id * 10);
    }
    encoder.flush();
    BinaryDecoder decoder = DecoderFactory.get().binaryDecoder(output.toByteArray(), null);
    assertEquals(10, reader.read(null, decoder).get("tail"));

    reader.setExpected(new Schema.Parser().parse(oldReader));
    for (int id = 2; id <= 3; id++) {
      GenericRecord record = reader.read(null, decoder);
      assertEquals(id, record.get("id"));
      assertEquals(id * 10, record.get("tail"));
    }
  }
}
