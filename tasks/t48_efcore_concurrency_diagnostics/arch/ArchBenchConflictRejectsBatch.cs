// Licensed to the .NET Foundation under one or more agreements.
// The .NET Foundation licenses this file to you under the MIT license.

using Microsoft.Data.Sqlite;

namespace Microsoft.EntityFrameworkCore;

public class ArchBenchConflictRejectsBatch
{
    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task StaleWriteRollsBackOtherChangesInSameSave(bool async)
    {
        using var connection = new SqliteConnection("Data Source=:memory:");
        connection.Open();
        var options = new DbContextOptionsBuilder<BatchContext>().UseSqlite(connection).Options;

        using var original = new BatchContext(options);
        original.Database.EnsureCreated();
        original.Rows.AddRange(
            new BatchRow { Id = 1, Version = 1, Value = "first" },
            new BatchRow { Id = 2, Version = 1, Value = "second" });
        original.SaveChanges();

        using var stale = new BatchContext(options);
        var rows = stale.Rows.OrderBy(row => row.Id).ToArray();
        var changed = original.Rows.Single(row => row.Id == 2);
        changed.Version = 2;
        changed.Value = "newer";
        original.SaveChanges();

        rows[0].Value = "unrelated write";
        rows[1].Value = "stale write";
        if (async)
        {
            await Assert.ThrowsAsync<DbUpdateConcurrencyException>(() => stale.SaveChangesAsync());
        }
        else
        {
            Assert.Throws<DbUpdateConcurrencyException>(() => stale.SaveChanges());
        }

        using var check = new BatchContext(options);
        Assert.Equal(new[] { "first", "newer" }, check.Rows.OrderBy(row => row.Id).Select(row => row.Value).ToArray());
    }

    private sealed class BatchContext(DbContextOptions<BatchContext> options) : DbContext(options)
    {
        public DbSet<BatchRow> Rows => Set<BatchRow>();

        protected override void OnModelCreating(ModelBuilder modelBuilder)
            => modelBuilder.Entity<BatchRow>().Property(row => row.Version).IsConcurrencyToken();
    }

    private sealed class BatchRow
    {
        public int Id { get; set; }
        public int Version { get; set; }
        public string Value { get; set; } = "";
    }
}
