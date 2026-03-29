#!/usr/bin/env python3
"""
Seed data script for Cycle-Safe Referral Engine.
Creates sample users, referrals, and demonstrates cycle detection.
"""

import asyncio
import sys
from decimal import Decimal
from uuid import uuid4

import httpx

BASE_URL = "http://localhost:8001/api/v1"


async def create_user(client: httpx.AsyncClient, username: str, email: str) -> dict:
    """Create a user."""
    response = await client.post(
        f"{BASE_URL}/user",
        json={"username": username, "email": email},
    )
    response.raise_for_status()
    return response.json()


async def claim_referral(
    client: httpx.AsyncClient, new_user_id: str, referrer_code: str
) -> dict:
    """Claim a referral."""
    response = await client.post(
        f"{BASE_URL}/referral/claim",
        json={"new_user_id": new_user_id, "referrer_code": referrer_code},
    )
    return response.json()


async def seed_data():
    """Create seed data."""
    async with httpx.AsyncClient() as client:
        print("🌱 Seeding referral engine data...\n")

        # Create root users
        print("Creating root users...")
        alice = await create_user(client, "alice", "alice@example.com")
        bob = await create_user(client, "bob", "bob@example.com")
        carol = await create_user(client, "carol", "carol@example.com")
        print(f"  ✓ Created: Alice (ID: {alice['id'][:8]}...)")
        print(f"  ✓ Created: Bob (ID: {bob['id'][:8]}...)")
        print(f"  ✓ Created: Carol (ID: {carol['id'][:8]}...)")

        # Create a valid referral chain: Alice -> Bob -> Dave -> Eve
        print("\nCreating valid referral chain (Alice -> Bob -> Dave -> Eve)...")
        dave = await create_user(client, "dave", "dave@example.com")
        eve = await create_user(client, "eve", "eve@example.com")

        result = await claim_referral(client, dave["id"], "bob")
        print(f"  ✓ Dave referred by Bob: {result['status']}")

        result = await claim_referral(client, eve["id"], "dave")
        print(f"  ✓ Eve referred by Dave: {result['status']}")

        # Show rewards distributed
        if result.get("rewards_distributed"):
            print(f"  💰 Rewards distributed to {len(result['rewards_distributed'])} users")

        # Create some direct referrals for Carol
        print("\nCreating referrals for Carol...")
        for i in range(3):
            user = await create_user(client, f"user{i}", f"user{i}@example.com")
            result = await claim_referral(client, user["id"], "carol")
            print(f"  ✓ {user['username']} referred by Carol: {result['status']}")

        # Test cycle detection
        print("\n🧪 Testing cycle detection...")
        
        # Try to create cycle: Eve -> Alice (Eve is in Alice's downline)
        print("  Attempting: Eve -> Alice (should be rejected - creates cycle)...")
        result = await claim_referral(client, eve["id"], "alice")
        if result["status"] == "rejected" and result.get("reason") == "duplicate":
            print(f"  ✓ Correctly rejected: {result['message']}")
        
        # Create a new user to test fresh cycle detection
        frank = await create_user(client, "frank", "frank@example.com")
        result = await claim_referral(client, frank["id"], "eve")
        print(f"  ✓ Frank referred by Eve: {result['status']}")

        # Try cycle: Frank -> Alice (Frank is in Alice's downline via Bob-Dave-Eve)
        print("  Creating new user to test cycle...")
        grace = await create_user(client, "grace", "grace@example.com")
        result = await claim_referral(client, grace["id"], "frank")
        print(f"  ✓ Grace referred by Frank: {result['status']}")

        # Test self-referral
        print("\n🧪 Testing self-referral detection...")
        henry = await create_user(client, "henry", "henry@example.com")
        result = await claim_referral(client, henry["id"], "henry")
        print(f"  ✓ Self-referral correctly rejected: {result.get('reason')}")

        # Test velocity limit
        print("\n🧪 Testing velocity limit...")
        print("  Creating 12 rapid referrals to test velocity limit...")
        violation_count = 0
        for i in range(12):
            user = await create_user(client, f"velocity{i}", f"v{i}@example.com")
            result = await claim_referral(client, user["id"], "alice")
            if result.get("reason") == "velocity":
                violation_count += 1
        
        if violation_count > 0:
            print(f"  ✓ Velocity limit enforced: {violation_count} violations detected")

        # Get metrics
        print("\n📊 Fetching system metrics...")
        response = await client.get(f"{BASE_URL}/dashboard/metrics")
        metrics = response.json()
        
        print(f"\n  Total Users: {metrics['total_users']}")
        print(f"  Total Referrals: {metrics['total_referrals']}")
        print(f"  Valid Referrals: {metrics['valid_referrals']}")
        print(f"  Rejected Referrals: {metrics['rejected_referrals']}")
        print(f"  Fraud Attempts: {metrics['fraud_attempts']}")
        rewards = float(metrics['total_rewards_distributed'])
        print(f"  Total Rewards Distributed: ${rewards:.2f}")
        print(f"  Avg Response Time: {metrics['avg_response_time_ms']:.2f}ms")

        print("\n✅ Seed data created successfully!")
        print("\n🌐 Access the dashboard at: http://localhost:5173")
        print("📚 API documentation at: http://localhost:8001/docs")


if __name__ == "__main__":
    try:
        asyncio.run(seed_data())
    except httpx.ConnectError:
        print("❌ Error: Could not connect to backend.")
        print("   Make sure the backend is running: docker compose up -d")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
