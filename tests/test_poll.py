from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError

from easy_social.extensions import db
from easy_social.models import Poll, PollOption, PollVote, Post, User
from easy_social.poll import option_stats, parse_poll_option_labels

pytestmark = pytest.mark.unit


def make_user(username: str) -> User:
    user = User(username=username, email=f"{username}@example.com")
    user.set_password("password")
    return user


def test_parse_poll_option_labels_accepts_two_to_four():
    labels, error = parse_poll_option_labels(["A", "B", ""])
    assert error is None
    assert labels == ["A", "B"]

    labels, error = parse_poll_option_labels(["A", "B", "C", "D"])
    assert error is None
    assert len(labels) == 4


def test_parse_poll_option_labels_rejects_too_few_or_duplicate():
    labels, error = parse_poll_option_labels(["Only one"])
    assert labels is None
    assert "at least" in error.lower()

    labels, error = parse_poll_option_labels(["A", "B", "C", "D", "E"])
    assert labels is None

    labels, error = parse_poll_option_labels(["Same", "Same"])
    assert labels is None
    assert "unique" in error.lower()


def test_option_stats_percentages():
    class Opt:
        def __init__(self, oid: int, label: str, position: int):
            self.id = oid
            self.label = label
            self.position = position

    options = [Opt(1, "A", 0), Opt(2, "B", 1)]
    stats = option_stats(options, {1: 1, 2: 3})
    assert stats[0].percent == 25.0
    assert stats[1].percent == 75.0
    assert stats[0].vote_count == 1
    assert stats[1].vote_count == 3


def test_option_stats_zero_votes():
    class Opt:
        def __init__(self, oid: int, label: str, position: int):
            self.id = oid
            self.label = label
            self.position = position

    stats = option_stats([Opt(1, "A", 0)], {})
    assert stats[0].percent == 0.0
    assert stats[0].vote_count == 0


def test_poll_vote_unique_per_user(app):
    with app.app_context():
        alice = make_user("alice")
        bob = make_user("bob")
        post = Post(author=alice, body="Question?", post_kind="poll")
        poll = Poll(post=post)
        poll.options.extend(
            [
                PollOption(label="Yes", position=0),
                PollOption(label="No", position=1),
            ]
        )
        db.session.add_all([alice, bob, post])
        db.session.commit()

        db.session.add(PollVote(poll=poll, option=poll.options[0], user=bob))
        db.session.commit()

        db.session.add(PollVote(poll=poll, option=poll.options[1], user=bob))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()
