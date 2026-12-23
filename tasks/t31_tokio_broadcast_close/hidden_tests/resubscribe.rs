#![cfg(feature = "sync")]

use std::task::Poll;
use tokio::sync::broadcast::{
    self,
    error::{RecvError, TryRecvError},
};
use tokio_test::task;

#[test]
fn resubscribe_to_closed_channel() {
    let (tx, rx) = broadcast::channel::<u32>(2);
    drop(tx);

    let mut resubscribed = rx.resubscribe();
    assert!(matches!(resubscribed.try_recv(), Err(TryRecvError::Closed)));

    let mut resubscribed_async = rx.resubscribe();
    let mut recv = task::spawn(resubscribed_async.recv());
    assert!(matches!(recv.poll(), Poll::Ready(Err(RecvError::Closed))));
}
