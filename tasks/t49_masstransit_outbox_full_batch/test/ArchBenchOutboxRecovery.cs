namespace MassTransit.Tests.ReliableMessaging
{
    using System;
    using System.Collections.Generic;
    using System.Linq;
    using System.Reflection;
    using System.Threading;
    using System.Threading.Tasks;
    using global::MassTransit.DependencyInjection;
    using global::MassTransit.Middleware;
    using global::MassTransit.Serialization;

    public sealed class ArchBenchOutboxRecovery
    {
        const int DeliveryLimit = 2;
        readonly int _messageCount;
        long _lastSequenceNumber = 2;

        public List<long> Sent { get; } = new();
        public List<long> Checkpoints { get; } = new();
        public List<long> LoadedAfter { get; } = new();
        public int CompletedDeliveries { get; private set; }
        public int ConsumerCalls { get; private set; }

        public ArchBenchOutboxRecovery(int messageCount)
        {
            _messageCount = messageCount;
        }

        public async Task Replay()
        {
            var captured = Stub<ConsumeContext>((member, args) => member switch
            {
                "GetSendEndpoint" => Task.FromResult(EndpointFor((Uri)args[0])),
                _ => throw new NotSupportedException(member)
            });
            var context = Stub<OutboxConsumeContext<Input>>((member, args) => member switch
            {
                "get_IsMessageConsumed" => true,
                "get_IsOutboxDelivered" => CompletedDeliveries > 0,
                "get_LastSequenceNumber" => _lastSequenceNumber,
                "get_ConsumeCompleted" => Task.CompletedTask,
                "get_CapturedContext" => captured,
                "get_CancellationToken" => CancellationToken.None,
                "get_MessageId" => null,
                "TryGetPayload" => false,
                "LoadOutboxMessages" => Task.FromResult(Load()),
                "NotifyOutboxMessageDelivered" => Checkpoint((OutboxMessageContext)args[0]),
                "SetDelivered" => Complete(),
                _ => throw new NotSupportedException(member)
            });
            var scope = Stub<IConsumeScopeContext<Input>>((member, _) =>
                member == "PushConsumeContext" ? new ScopeHandle() : throw new NotSupportedException(member));
            var consumer = Stub<IPipe<ConsumeContext<Input>>>((member, _) =>
                member == "Send" ? Consume() : throw new NotSupportedException(member));
            var pipe = new OutboxMessagePipe<Input>(new OutboxConsumeOptions { MessageDeliveryLimit = DeliveryLimit }, scope, consumer);
            await pipe.Send(context);
        }

        List<OutboxMessageContext> Load()
        {
            LoadedAfter.Add(_lastSequenceNumber);
            return Enumerable.Range(3, _messageCount).Select(sequence => (long)sequence)
                .Where(sequence => sequence > _lastSequenceNumber).Take(DeliveryLimit + 1)
                .Select(sequence => Stub<OutboxMessageContext>((member, _) => member switch
                {
                    "get_SequenceNumber" => sequence,
                    "get_DestinationAddress" => new Uri($"loopback://localhost/archbench/{sequence}"),
                    "get_Headers" => EmptyHeaders.Instance,
                    "get_MessageId" => Guid.Empty,
                    _ => throw new NotSupportedException(member)
                })).ToList();
        }

        ISendEndpoint EndpointFor(Uri destination)
        {
            return Stub<ISendEndpoint>((member, _) =>
            {
                if (member != "Send")
                    throw new NotSupportedException(member);

                Sent.Add(long.Parse(destination.Segments[^1]));
                return Task.CompletedTask;
            });
        }

        Task Checkpoint(OutboxMessageContext message)
        {
            _lastSequenceNumber = message.SequenceNumber;
            Checkpoints.Add(_lastSequenceNumber);
            return Task.CompletedTask;
        }

        Task Complete()
        {
            CompletedDeliveries++;
            return Task.CompletedTask;
        }

        Task Consume()
        {
            ConsumerCalls++;
            return Task.CompletedTask;
        }

        static T Stub<T>(Func<string, object[], object> handler) where T : class
        {
            var proxy = DispatchProxy.Create<T, OutboxStub>();
            ((OutboxStub)(object)proxy).Handler = handler;
            return proxy;
        }

        public class OutboxStub : DispatchProxy
        {
            public Func<string, object[], object> Handler { get; set; }
            protected override object Invoke(MethodInfo method, object[] arguments) => Handler(method.Name, arguments);
        }

        public sealed class Input { }

        sealed class ScopeHandle : IDisposable
        {
            public void Dispose() { }
        }
    }
}
