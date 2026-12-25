// Licensed to the .NET Foundation under one or more agreements.
// The .NET Foundation licenses this file to you under the MIT license.

using Microsoft.Data.Sqlite;

namespace Microsoft.EntityFrameworkCore;

public class ArchBenchConcurrencyDiagnostics
{
    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task ExposesExpectedAndActualRows(bool async)
    {
        using var connection = new SqliteConnection("Data Source=:memory:");
        connection.Open();
        var options = new DbContextOptionsBuilder<ArchBenchVersionContext>().UseSqlite(connection).Options;
        using var original = new ArchBenchVersionContext(options);
        original.Database.EnsureCreated();
        original.Rows.Add(new ArchBenchVersionRow { Id = 1, Version = 1, Value = "before" });
        original.SaveChanges();
        using var stale = new ArchBenchVersionContext(options);
        var candidate = stale.Rows.Single();
        original.Rows.Single().Version = 2;
        original.SaveChanges();
        candidate.Value = "stale";

        var exception = async
            ? await Assert.ThrowsAsync<DbUpdateConcurrencyException>(() => stale.SaveChangesAsync())
            : Assert.Throws<DbUpdateConcurrencyException>(() => stale.SaveChanges());
        Assert.Equal(1, Assert.IsType<int>(exception.Data["ExpectedRowsAffected"]));
        Assert.Equal(0, Assert.IsType<int>(exception.Data["ActualRowsAffected"]));
    }

    private sealed class ArchBenchVersionContext(DbContextOptions<ArchBenchVersionContext> options) : DbContext(options)
    {
        public DbSet<ArchBenchVersionRow> Rows => Set<ArchBenchVersionRow>();

        protected override void OnModelCreating(ModelBuilder modelBuilder)
            => modelBuilder.Entity<ArchBenchVersionRow>().Property(row => row.Version).IsConcurrencyToken();
    }

    private sealed class ArchBenchVersionRow
    {
        public int Id { get; set; }
        public int Version { get; set; }
        public string Value { get; set; } = "";
    }
}
