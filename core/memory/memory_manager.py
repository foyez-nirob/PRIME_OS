"""Contiguous Memory Manager implementing First-Fit, Best-Fit, and Worst-Fit."""

from typing import List, Optional, Dict
from core.memory.memory_block import MemoryBlock
from core.memory.allocation_strategy import AllocationStrategy
from core.memory.allocation import (
    AllocationRequest, AllocationOperation, MemoryAllocationError,
    InsufficientMemoryError, ExternalFragmentationError, StrategyComparisonResult
)
from core.memory.fragmentation import MemoryStatistics
from core.memory.first_fit import find_first_fit
from core.memory.best_fit import find_best_fit
from core.memory.worst_fit import find_worst_fit


class MemoryManager:
    """Manages contiguous memory allocation, deallocation, block coalescing, and fragmentation."""

    def __init__(self, total_size: int = 1000) -> None:
        if total_size <= 0:
            raise ValueError(f"Total memory size must be positive, got {total_size}")
        self._total_size: int = total_size
        self._blocks: List[MemoryBlock] = [
            MemoryBlock(start_address=0, size=total_size, is_allocated=False)
        ]
        self._history: List[AllocationOperation] = []
        self._step_counter: int = 0

    @property
    def total_size(self) -> int:
        """Total capacity of managed physical memory."""
        return self._total_size

    @property
    def blocks(self) -> List[MemoryBlock]:
        """Return a copy of current memory blocks in address order."""
        return [b.clone() for b in self._blocks]

    @property
    def history(self) -> List[AllocationOperation]:
        """Return operation history."""
        return list(self._history)

    def get_allocated_blocks(self) -> List[MemoryBlock]:
        """Return list of currently allocated memory blocks."""
        return [b.clone() for b in self._blocks if b.is_allocated]

    def get_free_blocks(self) -> List[MemoryBlock]:
        """Return list of currently free memory blocks."""
        return [b.clone() for b in self._blocks if b.is_free]

    def get_block_by_id(self, allocation_id: str) -> Optional[MemoryBlock]:
        """Retrieve an allocated block by its allocation identifier."""
        for b in self._blocks:
            if b.is_allocated and b.allocation_id == allocation_id:
                return b.clone()
        return None

    def allocate(
        self,
        allocation_id: str,
        size: int,
        strategy: AllocationStrategy = AllocationStrategy.FIRST_FIT,
        name: str = "",
        process_id: Optional[int] = None
    ) -> MemoryBlock:
        """Allocate contiguous memory using the specified strategy.
        
        Args:
            allocation_id: Unique identifier for this allocation.
            size: Size in units requested.
            strategy: First-Fit, Best-Fit, or Worst-Fit.
            name: Human-readable label.
            process_id: Optional ID of owning process.
            
        Returns:
            The allocated MemoryBlock.
            
        Raises:
            ValueError: If inputs are invalid or allocation_id already active.
            InsufficientMemoryError: If total free memory is less than size.
            ExternalFragmentationError: If total free >= size but no block is large enough.
        """
        self._step_counter += 1
        curr_step = self._step_counter

        # 1. Input validation
        if not allocation_id or not str(allocation_id).strip():
            msg = "Allocation identifier cannot be empty."
            self._record_op(curr_step, "ALLOCATE", str(allocation_id), size, None, strategy.value, False, msg)
            raise ValueError(msg)

        if size <= 0:
            msg = f"Requested memory size must be positive, got {size}."
            self._record_op(curr_step, "ALLOCATE", allocation_id, size, None, strategy.value, False, msg)
            raise ValueError(msg)

        # Check for duplicate active allocation identifier
        if any(b.is_allocated and b.allocation_id == allocation_id for b in self._blocks):
            msg = f"Allocation identifier '{allocation_id}' is already active in memory."
            self._record_op(curr_step, "ALLOCATE", allocation_id, size, None, strategy.value, False, msg)
            raise ValueError(msg)

        # 2. Strategy evaluation
        target_idx: Optional[int] = None
        if strategy == AllocationStrategy.FIRST_FIT:
            target_idx = find_first_fit(self._blocks, size)
        elif strategy == AllocationStrategy.BEST_FIT:
            target_idx = find_best_fit(self._blocks, size)
        elif strategy == AllocationStrategy.WORST_FIT:
            target_idx = find_worst_fit(self._blocks, size)
        else:
            raise ValueError(f"Unsupported allocation strategy: {strategy}")

        # 3. Handle allocation failure
        if target_idx is None:
            total_free = sum(b.size for b in self._blocks if b.is_free)
            largest_free = max((b.size for b in self._blocks if b.is_free), default=0)

            if total_free < size:
                msg = f"Insufficient total memory: requested {size} units, but only {total_free} units are free."
                self._record_op(curr_step, "ALLOCATE", allocation_id, size, None, strategy.value, False, msg)
                raise InsufficientMemoryError(msg)
            else:
                msg = (
                    f"External fragmentation detected: total free memory ({total_free} units) is sufficient, "
                    f"but no single contiguous free block is large enough for {size} units "
                    f"(largest free block is {largest_free} units)."
                )
                self._record_op(curr_step, "ALLOCATE", allocation_id, size, None, strategy.value, False, msg)
                raise ExternalFragmentationError(msg)

        # 4. Perform block allocation and splitting
        target_block = self._blocks[target_idx]
        allocated_name = name.strip() if name and name.strip() else allocation_id

        if target_block.size > size:
            # Split block: [start, start + size) allocated, [start + size, end) free
            allocated_block = MemoryBlock(
                start_address=target_block.start_address,
                size=size,
                is_allocated=True,
                allocation_id=allocation_id,
                process_id=process_id,
                name=allocated_name,
            )
            remaining_free_block = MemoryBlock(
                start_address=target_block.start_address + size,
                size=target_block.size - size,
                is_allocated=False,
            )
            # Replace target with [allocated_block, remaining_free_block]
            self._blocks[target_idx] = allocated_block
            self._blocks.insert(target_idx + 1, remaining_free_block)
            result_block = allocated_block
        else:
            # Exact fit
            target_block.is_allocated = True
            target_block.allocation_id = allocation_id
            target_block.process_id = process_id
            target_block.name = allocated_name
            result_block = target_block

        msg = f"Successfully allocated {size} units at address [{result_block.start_address}, {result_block.end_address}) using {strategy.value}."
        self._record_op(curr_step, "ALLOCATE", allocation_id, size, result_block.start_address, strategy.value, True, msg)
        return result_block.clone()

    def deallocate(self, allocation_id: str) -> MemoryBlock:
        """Deallocate an active memory region and coalesce adjacent free blocks.
        
        Args:
            allocation_id: Identifier of allocation to release.
            
        Returns:
            Copy of released MemoryBlock before coalescing.
            
        Raises:
            KeyError: If allocation_id does not exist or is already freed.
        """
        self._step_counter += 1
        curr_step = self._step_counter

        target_idx: Optional[int] = None
        for idx, b in enumerate(self._blocks):
            if b.is_allocated and b.allocation_id == allocation_id:
                target_idx = idx
                break

        if target_idx is None:
            msg = f"Unknown or inactive allocation identifier: '{allocation_id}'"
            self._record_op(curr_step, "DEALLOCATE", allocation_id, 0, None, None, False, msg)
            raise KeyError(msg)

        released_block = self._blocks[target_idx].clone()
        # Mark as free
        self._blocks[target_idx].is_allocated = False
        self._blocks[target_idx].allocation_id = None
        self._blocks[target_idx].process_id = None
        self._blocks[target_idx].name = ""

        # Coalesce adjacent free blocks
        self._coalesce_free_blocks()

        msg = f"Successfully freed allocation '{allocation_id}' ({released_block.size} units from [{released_block.start_address}, {released_block.end_address})). Adjacent free blocks coalesced."
        self._record_op(curr_step, "DEALLOCATE", allocation_id, released_block.size, released_block.start_address, None, True, msg)
        return released_block

    def _coalesce_free_blocks(self) -> None:
        """Merge all contiguous adjacent free blocks in physical memory."""
        idx = 0
        while idx < len(self._blocks) - 1:
            curr = self._blocks[idx]
            nxt = self._blocks[idx + 1]
            if curr.is_free and nxt.is_free:
                # Merge nxt into curr
                merged = MemoryBlock(
                    start_address=curr.start_address,
                    size=curr.size + nxt.size,
                    is_allocated=False,
                )
                self._blocks[idx] = merged
                del self._blocks[idx + 1]
            else:
                idx += 1

    def reset(self, new_total_size: Optional[int] = None) -> None:
        """Reset memory simulation to an initial completely free state."""
        self._step_counter += 1
        if new_total_size is not None:
            if new_total_size <= 0:
                raise ValueError(f"Total size must be positive, got {new_total_size}")
            self._total_size = new_total_size

        self._blocks = [
            MemoryBlock(start_address=0, size=self._total_size, is_allocated=False)
        ]
        msg = f"Memory reset. Total capacity: {self._total_size} units."
        self._record_op(self._step_counter, "RESET", "ALL", self._total_size, 0, None, True, msg)

    def get_statistics(self, pending_request_size: Optional[int] = None) -> MemoryStatistics:
        """Calculate complete memory layout statistics and fragmentation."""
        total_allocated = sum(b.size for b in self._blocks if b.is_allocated)
        total_free = sum(b.size for b in self._blocks if b.is_free)
        free_block_count = sum(1 for b in self._blocks if b.is_free)
        allocated_block_count = sum(1 for b in self._blocks if b.is_allocated)
        largest_free = max((b.size for b in self._blocks if b.is_free), default=0)

        utilization = (total_allocated / self._total_size * 100.0) if self._total_size > 0 else 0.0
        free_pct = (total_free / self._total_size * 100.0) if self._total_size > 0 else 0.0

        is_ext_frag = False
        ext_msg = "No external fragmentation detected."

        if pending_request_size is not None and pending_request_size > 0:
            if total_free >= pending_request_size and largest_free < pending_request_size:
                is_ext_frag = True
                ext_msg = (
                    f"External fragmentation detected: total free ({total_free} units) >= requested "
                    f"({pending_request_size} units), but largest single block is only {largest_free} units."
                )
        elif free_block_count > 1 and largest_free < total_free:
            is_ext_frag = True
            ext_msg = (
                f"Memory is fragmented into {free_block_count} free blocks. "
                f"Any request between {largest_free + 1} and {total_free} units will fail due to external fragmentation."
            )

        return MemoryStatistics(
            total_memory=self._total_size,
            total_allocated=total_allocated,
            total_free=total_free,
            free_block_count=free_block_count,
            allocated_block_count=allocated_block_count,
            largest_free_block=largest_free,
            memory_utilization=utilization,
            free_memory_percentage=free_pct,
            external_fragmentation=is_ext_frag,
            external_fragmentation_message=ext_msg,
            internal_fragmentation=0,
        )

    def clone(self) -> "MemoryManager":
        """Create an exact independent clone of this MemoryManager."""
        copy_mgr = MemoryManager(total_size=self._total_size)
        copy_mgr._blocks = [b.clone() for b in self._blocks]
        copy_mgr._history = list(self._history)
        copy_mgr._step_counter = self._step_counter
        return copy_mgr

    def compare_strategies(
        self,
        requests: List[AllocationRequest]
    ) -> Dict[AllocationStrategy, StrategyComparisonResult]:
        """Compare First-Fit, Best-Fit, and Worst-Fit on identical clones of the current state.
        
        Guaranteed to not mutate the active MemoryManager state.
        
        Args:
            requests: Sequence of allocation requests to evaluate.
            
        Returns:
            Mapping from AllocationStrategy to StrategyComparisonResult.
        """
        results: Dict[AllocationStrategy, StrategyComparisonResult] = {}

        for strategy in [AllocationStrategy.FIRST_FIT, AllocationStrategy.BEST_FIT, AllocationStrategy.WORST_FIT]:
            sim_manager = self.clone()
            succeeded: List[str] = []
            failed: List[str] = []
            reasons: dict = {}

            for req in requests:
                try:
                    sim_manager.allocate(
                        allocation_id=req.allocation_id,
                        size=req.size,
                        strategy=strategy,
                        name=req.name,
                        process_id=req.process_id,
                    )
                    succeeded.append(req.allocation_id)
                except MemoryAllocationError as e:
                    failed.append(req.allocation_id)
                    reasons[req.allocation_id] = str(e)
                except Exception as e:
                    failed.append(req.allocation_id)
                    reasons[req.allocation_id] = str(e)

            stats = sim_manager.get_statistics()
            results[strategy] = StrategyComparisonResult(
                strategy=strategy,
                succeeded_requests=succeeded,
                failed_requests=failed,
                failure_reasons=reasons,
                final_allocated=stats.total_allocated,
                final_free=stats.total_free,
                largest_free_block=stats.largest_free_block,
                free_block_count=stats.free_block_count,
                external_fragmentation=stats.external_fragmentation,
                blocks_summary=[b.to_dict() for b in sim_manager.blocks],
            )

        return results

    def _record_op(
        self,
        step: int,
        op_type: str,
        alloc_id: str,
        size: int,
        addr: Optional[int],
        strategy: Optional[str],
        success: bool,
        message: str
    ) -> None:
        """Append an event to the operation history."""
        self._history.append(
            AllocationOperation(
                step=step,
                operation_type=op_type,
                allocation_id=alloc_id,
                size=size,
                address=addr,
                strategy=strategy,
                success=success,
                message=message,
            )
        )
