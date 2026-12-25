import pytest

from cost_allocator.allocator import CloudCostAllocator, NoTaggedCostError


def test_tagged_cost_is_allocated_directly_to_its_team():
    allocator = CloudCostAllocator()
    allocator.add_resource_cost("vm-1", team="backend", cost=100.0)

    allocation = allocator.allocate()
    assert allocation == {"backend": 100.0}


def test_shared_cost_is_split_proportionally_between_teams():
    allocator = CloudCostAllocator()
    allocator.add_resource_cost("vm-1", team="backend", cost=300.0)
    allocator.add_resource_cost("vm-2", team="frontend", cost=100.0)
    allocator.add_resource_cost("lb-compartilhado", team=None, cost=40.0)

    allocation = allocator.allocate()
    # backend representa 75% do custo marcado, frontend 25%
    assert allocation["backend"] == pytest.approx(300.0 + 0.75 * 40.0)
    assert allocation["frontend"] == pytest.approx(100.0 + 0.25 * 40.0)


def test_multiple_resources_for_same_team_are_summed():
    allocator = CloudCostAllocator()
    allocator.add_resource_cost("vm-1", team="backend", cost=50.0)
    allocator.add_resource_cost("vm-2", team="backend", cost=50.0)

    allocation = allocator.allocate()
    assert allocation["backend"] == 100.0


def test_no_shared_cost_means_allocation_equals_tagged_cost():
    allocator = CloudCostAllocator()
    allocator.add_resource_cost("vm-1", team="backend", cost=100.0)
    allocator.add_resource_cost("vm-2", team="frontend", cost=200.0)

    allocation = allocator.allocate()
    assert allocation == {"backend": 100.0, "frontend": 200.0}


def test_shared_cost_with_no_tagged_cost_at_all_raises():
    allocator = CloudCostAllocator()
    allocator.add_resource_cost("lb-compartilhado", team=None, cost=40.0)

    with pytest.raises(NoTaggedCostError):
        allocator.allocate()


def test_no_resources_at_all_produces_empty_allocation():
    allocator = CloudCostAllocator()
    assert allocator.allocate() == {}


def test_total_cost_sums_tagged_and_shared():
    allocator = CloudCostAllocator()
    allocator.add_resource_cost("vm-1", team="backend", cost=100.0)
    allocator.add_resource_cost("lb-compartilhado", team=None, cost=40.0)

    assert allocator.total_cost() == pytest.approx(140.0)


def test_allocation_sums_back_to_total_cost():
    allocator = CloudCostAllocator()
    allocator.add_resource_cost("vm-1", team="backend", cost=300.0)
    allocator.add_resource_cost("vm-2", team="frontend", cost=100.0)
    allocator.add_resource_cost("lb-compartilhado", team=None, cost=40.0)

    allocation = allocator.allocate()
    assert sum(allocation.values()) == pytest.approx(allocator.total_cost())


def test_negative_cost_raises():
    allocator = CloudCostAllocator()
    with pytest.raises(ValueError):
        allocator.add_resource_cost("vm-1", team="backend", cost=-10.0)


def test_single_team_absorbs_all_shared_cost():
    allocator = CloudCostAllocator()
    allocator.add_resource_cost("vm-1", team="backend", cost=50.0)
    allocator.add_resource_cost("lb-compartilhado", team=None, cost=25.0)

    allocation = allocator.allocate()
    assert allocation["backend"] == pytest.approx(75.0)
