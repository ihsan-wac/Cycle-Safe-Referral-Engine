"""Graph service for DAG operations and cycle detection."""

import time
from typing import List, Optional, Set
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger

logger = get_logger(__name__)


class GraphService:
    """Service for graph-based operations on the referral system."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def would_create_cycle(
        self,
        child_id: str,
        parent_id: str,
    ) -> tuple[bool, float]:
        """
        Check if adding edge child_id -> parent_id would create a cycle.
        Uses PostgreSQL recursive CTE for efficient path checking.

        Returns:
            Tuple of (would_create_cycle, processing_time_ms)
        """
        start_time = time.time()

        # Direct self-referral check
        if child_id == parent_id:
            return True, (time.time() - start_time) * 1000

        # Use recursive CTE to check if parent can reach child
        query = text("""
            WITH RECURSIVE ancestor_path AS (
                -- Base case: start from the potential parent
                SELECT id, referrer_id, 1 as depth
                FROM users
                WHERE id = :parent_id
                
                UNION ALL
                
                -- Recursive: follow referrer chain upward
                SELECT u.id, u.referrer_id, ap.depth + 1
                FROM users u
                INNER JOIN ancestor_path ap ON u.id = ap.referrer_id
                WHERE ap.depth < 100  -- Safety limit
                  AND u.referrer_id IS NOT NULL
            )
            SELECT EXISTS(
                SELECT 1 FROM ancestor_path WHERE id = :child_id
            ) AS would_create_cycle
        """)

        result = await self.db.execute(
            query,
            {"parent_id": parent_id, "child_id": child_id},
        )
        row = result.fetchone()
        would_cycle = row[0] if row else False

        elapsed_ms = (time.time() - start_time) * 1000
        logger.debug(
            f"Cycle check: child={child_id}, parent={parent_id}, "
            f"would_cycle={would_cycle}, time={elapsed_ms:.2f}ms"
        )

        return would_cycle, elapsed_ms

    async def get_ancestor_chain(
        self,
        user_id: str,
        max_depth: int = 10,
    ) -> List[dict]:
        """
        Get the ancestor chain (upward path) for a user.
        Returns list of users from immediate referrer upward.
        """
        query = text("""
            WITH RECURSIVE ancestor_chain AS (
                -- Base case: start from the user
                SELECT 
                    u.id, 
                    u.username, 
                    u.email,
                    u.referrer_id,
                    u.reward_balance,
                    u.status,
                    0 as depth
                FROM users u
                WHERE u.id = :user_id
                
                UNION ALL
                
                -- Recursive: follow referrer chain upward
                SELECT 
                    u.id, 
                    u.username, 
                    u.email,
                    u.referrer_id,
                    u.reward_balance,
                    u.status,
                    ac.depth + 1
                FROM users u
                INNER JOIN ancestor_chain ac ON u.id = ac.referrer_id
                WHERE ac.depth < :max_depth
                  AND u.referrer_id IS NOT NULL
            )
            SELECT * FROM ancestor_chain
            WHERE depth > 0  -- Exclude the starting user
            ORDER BY depth
        """)

        result = await self.db.execute(
            query,
            {"user_id": user_id, "max_depth": max_depth},
        )
        rows = result.fetchall()

        return [
            {
                "id": str(row.id),
                "username": row.username,
                "email": row.email,
                "referrer_id": str(row.referrer_id) if row.referrer_id else None,
                "reward_balance": float(row.reward_balance),
                "status": row.status,
                "depth": row.depth,
            }
            for row in rows
        ]

    async def get_descendant_tree(
        self,
        user_id: str,
        max_depth: int = 5,
    ) -> List[dict]:
        """
        Get the descendant tree (downward) for a user.
        Returns hierarchical structure of referred users.
        """
        query = text("""
            WITH RECURSIVE descendant_tree AS (
                -- Base case: direct referrals
                SELECT 
                    u.id, 
                    u.username, 
                    u.email,
                    u.referrer_id,
                    u.reward_balance,
                    u.status,
                    1 as depth
                FROM users u
                WHERE u.referrer_id = :user_id
                
                UNION ALL
                
                -- Recursive: get their referrals
                SELECT 
                    u.id, 
                    u.username, 
                    u.email,
                    u.referrer_id,
                    u.reward_balance,
                    u.status,
                    dt.depth + 1
                FROM users u
                INNER JOIN descendant_tree dt ON u.referrer_id = dt.id
                WHERE dt.depth < :max_depth
            )
            SELECT * FROM descendant_tree
            ORDER BY depth, username
        """)

        result = await self.db.execute(
            query,
            {"user_id": user_id, "max_depth": max_depth},
        )
        rows = result.fetchall()

        # Build tree structure
        node_map = {}
        root_nodes = []

        for row in rows:
            node = {
                "id": str(row.id),
                "username": row.username,
                "email": row.email,
                "reward_balance": float(row.reward_balance),
                "status": row.status,
                "depth": row.depth,
                "children": [],
            }
            node_map[node["id"]] = node

            if str(row.referrer_id) == user_id:
                root_nodes.append(node)
            elif row.referrer_id and str(row.referrer_id) in node_map:
                node_map[str(row.referrer_id)]["children"].append(node)

        return root_nodes

    async def get_referral_stats(self, user_id: str) -> dict:
        """Get referral statistics for a user."""
        # Count direct and indirect referrals
        query = text("""
            WITH RECURSIVE all_referrals AS (
                SELECT id, 1 as depth
                FROM users
                WHERE referrer_id = :user_id
                
                UNION ALL
                
                SELECT u.id, ar.depth + 1
                FROM users u
                INNER JOIN all_referrals ar ON u.referrer_id = ar.id
                WHERE ar.depth < 10
            )
            SELECT 
                COUNT(*) as total_referrals,
                COUNT(*) FILTER (WHERE depth = 1) as direct_referrals,
                MAX(depth) as max_depth
            FROM all_referrals
        """)

        result = await self.db.execute(query, {"user_id": user_id})
        row = result.fetchone()

        return {
            "total_referrals": row.total_referrals if row else 0,
            "direct_referrals": row.direct_referrals if row else 0,
            "max_depth": row.max_depth if row else 0,
        }

    async def build_referral_edges(
        self,
        child_id: str,
        parent_id: str,
    ) -> None:
        """
        Build all referral edges when a new referral is created.
        This creates edges from the new user to all ancestors.
        """
        from app.models.referral import ReferralEdge

        # Get ancestor chain including the immediate parent
        ancestors = await self.get_ancestor_chain(parent_id, max_depth=10)

        # Insert edges: child -> parent (depth 1), child -> grandparent (depth 2), etc.
        edges = []

        # Direct edge to immediate referrer
        edges.append(
            ReferralEdge(
                child_id=child_id,
                parent_id=parent_id,
                depth=1,
            )
        )

        # Edges to ancestors
        for ancestor in ancestors:
            edges.append(
                ReferralEdge(
                    child_id=child_id,
                    parent_id=ancestor["id"],
                    depth=ancestor["depth"] + 1,
                )
            )

        # Bulk insert edges
        for edge in edges:
            self.db.add(edge)

        await self.db.flush()
        logger.info(f"Created {len(edges)} referral edges for user {child_id}")
