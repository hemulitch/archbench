namespace MassTransit.Tests.ReliableMessaging
{
    using System.Threading.Tasks;
    using NUnit.Framework;

    [TestFixture]
    public class ArchBenchOutboxPageTest
    {
        [Test]
        public async Task CompletesOnlyWhenTheLastPageFitsTheLimit()
        {
            var exact = await ArchBenchOutboxRecovery.Replay(2);
            var overflow = await ArchBenchOutboxRecovery.Replay(3);
            Assert.That(exact.CompletedDeliveries, Is.EqualTo(1));
            Assert.That(overflow.CompletedDeliveries, Is.Zero);
        }
    }
}
