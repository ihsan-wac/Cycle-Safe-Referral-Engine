"""Tests for cycle detection algorithm."""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.services.graph_service import GraphService


@pytest.fixture
async def test_users(db_session: AsyncSession):
    """Create test users for cycle detection tests."""
    users = []
    for i in range(5):
        user = User(
            email=f"user{i}@test.com",
            username=f"user{i}",
        )
        db_session.add(user)
        users.append(user)

    await db_session.flush()
    return users


class TestCycleDetection:
    """Test cycle detection scenarios."""

    @pytest.mark.asyncio
    async def test_self_referral_cycle(self, db_session: AsyncSession, test_users):
        """Test that self-referral is detected as a cycle."""
        user = test_users[0]
        service = GraphService(db_session)

        would_cycle, time_ms = await service.would_create_cycle(
            str(user.id), str(user.id)
        )

        assert would_cycle is True
        assert time_ms < 100  # Should be very fast

    @pytest.mark.asyncio
    async def test_simple_cycle_detection(self, db_session: AsyncSession, test_users):
        """Test simple 2-node cycle: A -> B, B tries -> A."""
        user_a, user_b = test_users[0], test_users[1]
        service = GraphService(db_session)

        # Create A -> B relationship
        user_b.referrer_id = str(user_a.id)
        await db_session.flush()

        # Check if B -> A would create cycle
        would_cycle, _ = await service.would_create_cycle(
            str(user_a.id), str(user_b.id)  # A trying to refer B's referrer (B)
        )

        # Wait, we need to check if B -> A creates cycle
        # B is already referred by A, so if B refers A, that's a cycle
        would_cycle, _ = await service.would_create_cycle(
            str(user_b.id), str(user_a.id)
        )
        assert would_cycle is True

    @pytest.mark.asyncio
    async def test_deep_cycle_detection(self, db_session: AsyncSession, test_users):
        """Test multi-hop cycle: A -> B -> C -> D, D tries -> A."""
        user_a, user_b, user_c, user_d = test_users[0:4]
        service = GraphService(db_session)

        # Create chain A -> B -> C -> D
        user_b.referrer_id = str(user_a.id)
        user_c.referrer_id = str(user_b.id)
        user_d.referrer_id = str(user_c.id)
        await db_session.flush()

        # Check if D -> A would create cycle
        would_cycle, time_ms = await service.would_create_cycle(
            str(user_d.id), str(user_a.id)
        )

        assert would_cycle is True
        assert time_ms < 100  # Performance requirement

    @pytest.mark.asyncio
    async def test_valid_referral_no_cycle(
        self, db_session: AsyncSession, test_users
    ):
        """Test that valid referrals don't trigger false positives."""
        user_a, user_b, user_c = test_users[0:3]
        service = GraphService(db_session)

        # Create A -> B
        user_b.referrer_id = str(user_a.id)
        await db_session.flush()

        # C referring B should be fine (no cycle)
        would_cycle, _ = await service.would_create_cycle(
            str(user_c.id), str(user_b.id)
        )

        assert would_cycle is False

    @pytest.mark.asyncio
    async def test_ancestor_chain(self, db_session: AsyncSession, test_users):
        """Test ancestor chain retrieval."""
        user_a, user_b, user_c = test_users[0:3]
        service = GraphService(db_session)

        # Create chain A -> B -> C
        user_b.referrer_id = str(user_a.id)
        user_c.referrer_id = str(user_b.id)
        await db_session.flush()

        # Get C's ancestors
        ancestors = await service.get_ancestor_chain(str(user_c.id))

        assert len(ancestors) == 2
        assert ancestors[0]["id"] == str(user_b.id)  # Immediate referrer
        assert ancestors[1]["id"] == str(user_a.id)  # Grand-referrer


class TestPerformance:
    """Performance tests for cycle detection."""

    @pytest.mark.asyncio
    async def test_cycle_detection_under_100ms(self, db_session: AsyncSession):
        """Ensure cycle detection meets <100ms requirement."""
        # Create a chain of users
        users = []
        for i in range(10):
            user = User(email=f"perf{i}@test.com", username=f"perf{i}")
            db_session.add(user)
            users.append(user)

        await db_session.flush()

        # Create a long chain
        for i in range(1, len(users)):
            users[i].referrer_id = str(users[i - 1].id)

        await db_session.flush()

        service = GraphService(db_session)

        # Test cycle detection at end of chain
        would_cycle, time_ms = await service.would_create_cycle(
            str(users[-1].id), str(users[0].id)
        )

        assert would_cycle is True
        assert time_ms < 100, f"Cycle detection took {time_ms}ms, exceeding 100ms limit"
