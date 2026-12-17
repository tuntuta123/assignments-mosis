"""
Atomic models for the production line.

Generator and Sink are provided. Do not edit them.
Implement Queue, Machine, Oven, Combiner, and RepairPool.

Wrap every output value in a one-element list. If an input is still a list,
unwrap it with unwrap().

PyPDEVS Classic DEVS fires one atomic model at a time. If another model is
selected first and sends an input, only extTransition runs. Subtract the
elapsed time from a time advance that is still in the future. If the internal
event was already due, leave a time advance of 0 so it still happens.
"""

from enum import Enum
import random

from pypdevs.DEVS import AtomicDEVS

from environment import INF, Workpiece, ProductC, unwrap


class RepairPolicy(Enum):
    FIFO = "fifo"
    PRIORITY = "priority"


# Stations that can break. FIFO uses this order only to break ties between
# requests that arrive at the same simulation time.
FIFO_TIE = ("oven", "processA", "processB", "combiner")

# Priority always serves in this order, including requests that are already waiting.
PRIORITY = ("oven", "combiner", "processA", "processB")


def normalize_policy(policy):
    if isinstance(policy, RepairPolicy):
        return policy
    if isinstance(policy, str):
        key = policy.strip().lower()
        if key == "fifo":
            return RepairPolicy.FIFO
        if key == "priority":
            return RepairPolicy.PRIORITY
    raise ValueError(f"repair policy must be FIFO or priority, got {policy!r}")


def default_conf(model, inputs):
    """Internal transition first, then the external transition at the same instant."""
    model.intTransition()
    model.elapsed = 0.0
    model.extTransition(inputs)
    return model.state


def station_statistics(state, simulation_time):
    """
    Counters read by the runner.

    Add elapsed simulated time onto time_working, time_waiting, or
    time_repairing in the transition functions. This helper only reads them.
    It recognises the phases "working", "waiting_for_repair", and "repairing"
    for the interval that is still open at simulation_time.
    """
    extra = max(0.0, simulation_time - state.current_time)
    working = state.time_working
    waiting = state.time_waiting
    repairing = state.time_repairing
    if state.phase == "working":
        working += extra
    elif state.phase == "waiting_for_repair":
        waiting += extra
    elif state.phase == "repairing":
        repairing += extra
    span = simulation_time if simulation_time > 0.0 else 1.0
    return {
        "time_working": working,
        "time_waiting": waiting,
        "time_repairing": repairing,
        "num_breakdowns": state.num_breakdowns,
        "num_completed": state.num_completed,
        "utilization": (working + waiting + repairing) / span,
    }


### PROVIDED: Generator and Sink — do not edit these two models ###


class GeneratorState:
    def __init__(self, seed):
        self.current_time = 0.0
        self.sigma = INF
        self.next_product = None
        self.count = 0
        self.rng = random.Random(seed)

    def __repr__(self):
        return f"GeneratorState(t={self.current_time:.3f}, next={self.next_product})"


class Generator(AtomicDEVS):
    """
    Emits workpieces of one kind forever. Interarrival times are exponential
    with rate lambd (workpieces per second).
    """

    def __init__(self, name, kind, seed=0, lambd=1.0 / 600.0):
        super().__init__(name)
        if kind not in ("A", "B"):
            raise ValueError(f"Generator kind must be 'A' or 'B', got {kind!r}")
        if lambd <= 0:
            raise ValueError("lambd must be positive")
        self.kind = kind
        self.lambd = lambd
        self.out_part = self.addOutPort("out_part")
        self.state = GeneratorState(seed)
        self._schedule()

    def _schedule(self):
        delay = self.state.rng.expovariate(self.lambd)
        self.state.sigma = delay
        self.state.next_product = Workpiece(
            self.kind,
            self.state.current_time + delay,
            f"{self.kind}{self.state.count}",
        )
        self.state.count += 1

    def extTransition(self, inputs):
        return self.state

    def timeAdvance(self):
        return self.state.sigma

    def outputFnc(self):
        return {self.out_part: [self.state.next_product]}

    def intTransition(self):
        self.state.current_time += self.state.sigma
        self._schedule()
        return self.state

    def confTransition(self, inputs):
        return default_conf(self, inputs)


class SinkState:
    def __init__(self, target_num):
        self.products = []
        self.current_time = 0.0
        self.target_num = target_num
        self.level = 0
        self.phase = "idle"
        self.sigma = INF

    def __repr__(self):
        return (
            f"SinkState(n={len(self.products)}/{self.target_num}, "
            f"level={self.level}, phase={self.phase})"
        )


class Sink(AtomicDEVS):
    """
    Pulls finished products from queue 7 and stops after target_num units of C.

    Like a machine, it requests a product only when it is idle and queue 7 is
    non-empty. Flow time is the ship time minus the average of the two
    component emission times.
    """

    def __init__(self, target_num=500):
        super().__init__("Sink")
        if target_num < 1:
            raise ValueError("target_num must be at least 1")
        self.state = SinkState(target_num)
        self.in_level = self.addInPort("in_level")
        self.in_part = self.addInPort("in_part")
        self.out_request = self.addOutPort("out_request")

    def _need_more(self):
        return len(self.state.products) < self.state.target_num

    def _maybe_request(self):
        if self.state.phase == "idle" and self._need_more() and self.state.level > 0:
            self.state.phase = "request"
            self.state.sigma = 0.0

    def extTransition(self, inputs):
        self.state.current_time += self.elapsed
        if self.state.sigma < INF:
            self.state.sigma = max(0.0, self.state.sigma - self.elapsed)

        if self.in_level in inputs:
            self.state.level = unwrap(inputs[self.in_level])

        product = unwrap(inputs[self.in_part]) if self.in_part in inputs else None
        if product is not None:
            ship_time = self.state.current_time
            product.flow_time = ship_time - (
                product.part_a.arrival_time + product.part_b.arrival_time
            ) / 2.0
            self.state.products.append(product)
            if self._need_more():
                self.state.phase = "idle"
                self.state.sigma = INF
            else:
                self.state.phase = "done"
                self.state.sigma = INF

        self._maybe_request()
        return self.state

    def timeAdvance(self):
        return self.state.sigma

    def outputFnc(self):
        if self.state.phase == "request":
            return {self.out_request: ["request"]}
        return {}

    def intTransition(self):
        self.state.current_time += self.state.sigma
        self.state.phase = "idle"
        self.state.sigma = INF
        return self.state

    def confTransition(self, inputs):
        return default_conf(self, inputs)

    def termination_condition(self):
        return len(self.state.products) >= self.state.target_num


### END PROVIDED — implement Queue, Machine, Oven, Combiner, RepairPool below ###


class QueueState:
    def __init__(self):
        self.parts = []
        # Spoilage extension: time at which each part entered (same order as parts)
        self.entry_times = []
        # Spoilage extension: number of spoiled (discarded) parts per kind
        self.lost = {"A": 0, "B": 0}
        self.pending = False
        self.phase = "announce"
        self.sigma = 0.0
        self.current_time = 0.0
        # Area under the length-versus-time curve. Update it when simulated time advances.
        self.total_area = 0.0

    def __repr__(self):
        return (f"QueueState(n={len(self.parts)}, pending={self.pending}, "
                f"phase={self.phase}, lost={self.lost})")


class Queue(AtomicDEVS):
    """
    Unbounded FIFO queue.

    Announce out_level once at the start (the initial length is 0) and again
    whenever the length changes. Remember at most one downstream request.
    When a request is waiting and the queue is non-empty, serve the head with
    time advance 0. That output carries the head on out_part and the length
    after the departure on out_level.

    Spoilage extension: a part that waits longer than spoil_after seconds is
    discarded and counted in state.lost. The queue is FIFO, so the head is
    always the oldest part and the next one to spoil. spoil_after = INF (the
    default) means parts never spoil, which gives the original queue.
    """

    def __init__(self, name, spoil_after=INF):
        super().__init__(name)
        self.spoil_after = spoil_after
        self.in_part = self.addInPort("in_part")
        self.in_request = self.addInPort("in_request")
        self.out_part = self.addOutPort("out_part")
        self.out_level = self.addOutPort("out_level")
        self.state = QueueState()

    def _wait_for_spoil(self):
        """Nothing else to do: wait until the head spoils (or forever)."""
        if self.state.parts and self.spoil_after < INF:
            self.state.phase = "spoil"
            spoil_time = self.state.entry_times[0] + self.spoil_after
            self.state.sigma = max(0.0, spoil_time - self.state.current_time)
        else:
            self.state.phase = "idle"
            self.state.sigma = INF

    def extTransition(self, inputs):
        self.state.total_area += len(self.state.parts) * self.elapsed
        self.state.current_time += self.elapsed

        if self.in_part in inputs:
            self.state.parts.append(unwrap(inputs[self.in_part]))
            self.state.entry_times.append(self.state.current_time)
            self.state.phase = "announce"
            self.state.sigma = 0.0

        if self.in_request in inputs:
            self.state.pending = True

        if self.state.pending == True and len(self.state.parts) > 0:
            self.state.phase = "serve"
            self.state.sigma = 0.0

        elif self.state.phase not in ("announce", "serve"):
            # an input interrupted the wait for the next spoil: recompute it
            self._wait_for_spoil()

        return self.state

    def timeAdvance(self):
        return self.state.sigma

    def outputFnc(self):
        if self.state.phase == "announce":
            return {self.out_level: [len(self.state.parts)]}

        if self.state.phase == "serve":
            return {
                self.out_part: [self.state.parts[0]],
                self.out_level: [len(self.state.parts) - 1]
            }

        if self.state.phase == "spoil":
            # the head is discarded: announce the length after its removal
            return {self.out_level: [len(self.state.parts) - 1]}

        return {}

    def intTransition(self):
        # with spoilage the queue can now wait a positive time internally
        self.state.total_area += len(self.state.parts) * self.state.sigma
        self.state.current_time += self.state.sigma

        if self.state.phase == "serve":
            self.state.parts.pop(0)
            self.state.entry_times.pop(0)
            self.state.pending = False

        elif self.state.phase == "spoil":
            spoiled = self.state.parts.pop(0)
            self.state.entry_times.pop(0)
            self.state.lost[spoiled.kind] += 1

        self._wait_for_spoil()
        return self.state

    def confTransition(self, inputs):
        return default_conf(self, inputs)

    def get_average_length(self, simulation_time):
        if simulation_time <= 0.0:
            return 0.0
        extra = max(0.0, simulation_time - self.state.current_time) * len(self.state.parts)
        return (self.state.total_area + extra) / simulation_time


class MachineState:
    def __init__(self, seed):
        self.phase = "idle"
        self.sigma = INF
        self.current_time = 0.0
        self.held = None
        self.level = 0
        self.rng = random.Random(seed)
        self.time_working = 0.0
        self.time_waiting = 0.0
        self.time_repairing = 0.0
        self.num_breakdowns = 0
        self.num_completed = 0
        #extra to determine if a machine will break before finishing its process
        self.will_break = False

    def __repr__(self):
        return f"MachineState(phase={self.phase}, held={self.held}, level={self.level})"


class Machine(AtomicDEVS):
    """
    Capacity-1 process machine.

    Request a part only when idle and the upstream level is positive.
    At the start of every attempt, sample a time-to-breakdown from
    state.rng.expovariate(break_rate). A shorter time than proc_time fails
    the attempt: the workpiece stays, and the machine asks the repair pool
    for a repairman. After the repair, start a new attempt from scratch.
    A rate of 0 never breaks. Send the finished workpiece on out_part; the
    machine does not wait for space downstream.
    """

    def __init__(self, name, machine_id, proc_time, repair_time, break_rate, seed):
        super().__init__(name)
        self.machine_id = machine_id
        self.proc_time = proc_time
        self.repair_time = repair_time
        self.break_rate = break_rate
        self.in_level = self.addInPort("in_level")
        self.in_part = self.addInPort("in_part")
        self.in_repair = self.addInPort("in_repair")
        self.out_request = self.addOutPort("out_request")
        self.out_part = self.addOutPort("out_part")
        self.out_repair_request = self.addOutPort("out_repair_request")
        self.out_repair_release = self.addOutPort("out_repair_release")
        self.state = MachineState(seed)

    def extTransition(self, inputs):
        self.state.current_time += self.elapsed

        if self.state.phase == "working":
            self.state.time_working += self.elapsed
        elif self.state.phase == "waiting_for_repair":
            self.state.time_waiting += self.elapsed
        elif self.state.phase == "repairing":
            self.state.time_repairing += self.elapsed

        if self.state.sigma < INF:
            self.state.sigma = max(0.0, self.state.sigma - self.elapsed)

        if self.in_level in inputs:
            self.state.level = unwrap(inputs[self.in_level])

        if self.in_part in inputs and self.state.phase == "waiting_for_part":
            self.state.held = unwrap(inputs[self.in_part])
            self.state.phase = "working"

            breakdown_time = INF

            if self.break_rate > 0:
                breakdown_time = self.state.rng.expovariate(self.break_rate)

            self.state.will_break = breakdown_time < self.proc_time
            self.state.sigma = min(self.proc_time, breakdown_time)

        if self.in_repair in inputs and self.state.phase == "waiting_for_repair":
            self.state.phase = "repairing"
            self.state.sigma = self.repair_time

        if self.state.phase == "idle" and self.state.level > 0:
            self.state.phase = "request"
            self.state.sigma = 0.0

        return self.state

    def timeAdvance(self):
        return self.state.sigma

    def outputFnc(self):
        if self.state.phase == "repairing":
            return {self.out_repair_release : [self.machine_id]}

        if self.state.phase == "request":
            return {self.out_request: ["request"]}

        if self.state.phase == "working":
            if self.state.will_break == True:
                return {self.out_repair_request: [self.machine_id]}
            else:
                return {self.out_part: [self.state.held]}
        
        return {}
        
    def intTransition(self):
        self.state.current_time += self.state.sigma

        if self.state.phase == "repairing":
            self.state.time_repairing += self.state.sigma
            self.state.phase = "working"

            breakdown_time = INF

            if self.break_rate > 0:
                breakdown_time = self.state.rng.expovariate(self.break_rate)

            self.state.will_break = breakdown_time < self.proc_time
            self.state.sigma = min(self.proc_time, breakdown_time)

        elif self.state.will_break and self.state.phase == "working":
            self.state.time_working += self.state.sigma
            self.state.phase = "waiting_for_repair"
            self.state.sigma = INF
            self.state.num_breakdowns += 1

        elif self.state.phase == "working" and not self.state.will_break:
            self.state.time_working += self.state.sigma
            self.state.phase = "idle"
            self.state.sigma = INF
            self.state.num_completed += 1
            self.state.held = None

        elif self.state.phase == "request":
            self.state.phase = "waiting_for_part"
            self.state.sigma = INF

        if self.state.phase == "idle" and self.state.level > 0:
            self.state.phase = "request"
            self.state.sigma = 0.0

        return self.state

    def confTransition(self, inputs):
        return default_conf(self, inputs)

    def get_statistics(self, simulation_time):
        return station_statistics(self.state, simulation_time)


class OvenState:
    def __init__(self, seed):
        self.phase = "idle"
        self.sigma = INF
        self.current_time = 0.0
        self.held = None
        self.level_a = 0
        self.level_b = 0
        self.preference = "A"
        self.rng = random.Random(seed)
        self.time_working = 0.0
        self.time_waiting = 0.0
        self.time_repairing = 0.0
        self.num_breakdowns = 0
        self.num_completed = 0
        self.will_break = False

    def __repr__(self):
        return (
            f"OvenState(phase={self.phase}, held={self.held}, "
            f"prefer={self.preference}, levels=({self.level_a}, {self.level_b}))"
        )


class Oven(AtomicDEVS):
    """
    Shared oven. Preference starts at A.

    Load the preferred type when its queue is non-empty. If that queue is
    empty and the other is not, load the other type and leave the preference
    unchanged. Flip the preference only when the preferred type is loaded.
    Heated A leaves on out_part_a and heated B on out_part_b.
    Breakdowns and repairs follow the same rules as Machine.
    """

    def __init__(self, proc_time, repair_time, break_rate, seed):
        super().__init__("Oven")
        self.machine_id = "oven"
        self.proc_time = proc_time
        self.repair_time = repair_time
        self.break_rate = break_rate
        self.in_level_a = self.addInPort("in_level_a")
        self.in_level_b = self.addInPort("in_level_b")
        self.in_part_a = self.addInPort("in_part_a")
        self.in_part_b = self.addInPort("in_part_b")
        self.in_repair = self.addInPort("in_repair")
        self.out_request_a = self.addOutPort("out_request_a")
        self.out_request_b = self.addOutPort("out_request_b")
        self.out_part_a = self.addOutPort("out_part_a")
        self.out_part_b = self.addOutPort("out_part_b")
        self.out_repair_request = self.addOutPort("out_repair_request")
        self.out_repair_release = self.addOutPort("out_repair_release")
        self.state = OvenState(seed)

    def extTransition(self, inputs):

        self.state.current_time += self.elapsed

        if self.state.sigma < INF:
            self.state.sigma = max(0.0, self.state.sigma - self.elapsed)

        if self.state.phase == "working":
            self.state.time_working += self.elapsed
        elif self.state.phase == "waiting_for_repair":
            self.state.time_waiting += self.elapsed
        elif self.state.phase == "repairing":
            self.state.time_repairing += self.elapsed

        if self.in_level_a in inputs:
            self.state.level_a = unwrap(inputs[self.in_level_a])

        if self.in_level_b in inputs:
            self.state.level_b = unwrap(inputs[self.in_level_b])

        if self.state.phase == "idle":
            if self.state.level_a > 0 and (self.state.preference == "A" or self.state.level_b == 0):
                self.state.phase = "request_a"
                self.state.sigma = 0.0

            elif self.state.level_b > 0 and (self.state.preference == "B" or self.state.level_a == 0):
                self.state.phase = "request_b"
                self.state.sigma = 0.0

        if self.state.phase == "waiting_for_part":
            if self.in_part_a in inputs:
                self.state.held = unwrap(inputs[self.in_part_a])

                if self.state.preference == "A":
                    self.state.preference = "B"

            elif self.in_part_b in inputs:
                self.state.held = unwrap(inputs[self.in_part_b])

                if self.state.preference == "B":
                    self.state.preference = "A"

            if self.state.held is not None:
                self.state.phase = "working"

                breakdown_time = INF

                if self.break_rate > 0:
                    breakdown_time = self.state.rng.expovariate(self.break_rate)

                self.state.will_break = breakdown_time < self.proc_time
                self.state.sigma = min(self.proc_time, breakdown_time)

        if self.in_repair in inputs and self.state.phase == "waiting_for_repair":
            self.state.phase = "repairing"
            self.state.sigma = self.repair_time

        return self.state

    def timeAdvance(self):
        return self.state.sigma

    def outputFnc(self):
        if self.state.phase == "repairing":
            return {self.out_repair_release : [self.machine_id] }
            
        if self.state.phase == "working" and self.state.held.kind == "A":
            if self.state.will_break == False:
                return {self.out_part_a : [self.state.held] }
            return {self.out_repair_request : [self.machine_id] }

        if self.state.phase == "working" and self.state.held.kind == "B":
            if self.state.will_break == False:
                return {self.out_part_b : [self.state.held] }
            return {self.out_repair_request : [self.machine_id] }

        if self.state.phase == "request_b":
            return {self.out_request_b : ["request_b"]}

        if self.state.phase == "request_a":
            return {self.out_request_a : ["request_a"]}

        return {}

    def intTransition(self):
        self.state.current_time += self.state.sigma
        if self.state.will_break and self.state.phase == "working":
            self.state.num_breakdowns += 1
            self.state.time_working += self.state.sigma
            self.state.phase = "waiting_for_repair"
            self.state.sigma = INF

        elif not self.state.will_break and self.state.phase == "working":
            self.state.num_completed += 1
            self.state.time_working += self.state.sigma
            self.state.phase = "idle"
            self.state.sigma = INF
            self.state.held = None

        elif self.state.phase == "repairing":
            self.state.phase = "working"
            self.state.time_repairing += self.state.sigma
            
            breakdown_time = INF
            
            if self.break_rate > 0:
                breakdown_time = self.state.rng.expovariate(self.break_rate)
            
            self.state.will_break = breakdown_time < self.proc_time
            self.state.sigma = min(self.proc_time, breakdown_time)

        elif self.state.phase == "request_a" or self.state.phase == "request_b":
            self.state.phase = "waiting_for_part"
            self.state.sigma = INF


        if self.state.phase == "idle":
            if self.state.level_a > 0 and (self.state.preference == "A" or self.state.level_b == 0):
                self.state.phase = "request_a"
                self.state.sigma = 0.0
                
            elif self.state.level_b > 0 and (self.state.preference == "B" or self.state.level_a == 0):
                self.state.phase = "request_b"
                self.state.sigma = 0.0

        return self.state

    def confTransition(self, inputs):
        return default_conf(self, inputs)

    def get_statistics(self, simulation_time):
        return station_statistics(self.state, simulation_time)


class CombinerState:
    def __init__(self, seed):
        self.phase = "idle"
        self.sigma = INF
        self.current_time = 0.0
        self.held_a = None
        self.held_b = None
        self.level_a = 0
        self.level_b = 0
        self.rng = random.Random(seed)
        self.time_working = 0.0
        self.time_waiting = 0.0
        self.time_repairing = 0.0
        self.num_breakdowns = 0
        self.num_completed = 0
        self.will_break = False

    def __repr__(self):
        return f"CombinerState(phase={self.phase}, held=({self.held_a}, {self.held_b}))"


class Combiner(AtomicDEVS):
    """
    Assembles one C from one processed A and one processed B.

    Request from both upstream queues in the same output, or from neither.
    Do not request while one of those queues is empty, and do not keep one
    part while waiting for the other queue to become non-empty.
    The finished C leaves on out_part. Breakdowns and repairs follow Machine.
    """

    def __init__(self, proc_time, repair_time, break_rate, seed):
        super().__init__("Combiner")
        self.machine_id = "combiner"
        self.proc_time = proc_time
        self.repair_time = repair_time
        self.break_rate = break_rate
        self.in_level_a = self.addInPort("in_level_a")
        self.in_level_b = self.addInPort("in_level_b")
        self.in_part_a = self.addInPort("in_part_a")
        self.in_part_b = self.addInPort("in_part_b")
        self.in_repair = self.addInPort("in_repair")
        self.out_request_a = self.addOutPort("out_request_a")
        self.out_request_b = self.addOutPort("out_request_b")
        self.out_part = self.addOutPort("out_part")
        self.out_repair_request = self.addOutPort("out_repair_request")
        self.out_repair_release = self.addOutPort("out_repair_release")
        self.state = CombinerState(seed)

    def extTransition(self, inputs):
        self.state.current_time += self.elapsed
        if self.state.sigma < INF:
                self.state.sigma = max(0.0, self.state.sigma - self.elapsed)
        
        if self.state.phase == "working":
            self.state.time_working += self.elapsed
        elif self.state.phase == "waiting_for_repair":
            self.state.time_waiting += self.elapsed
        elif self.state.phase == "repairing":
            self.state.time_repairing += self.elapsed

        if self.in_level_a in inputs:
            self.state.level_a = unwrap(inputs[self.in_level_a])

        if self.in_level_b in inputs:
            self.state.level_b = unwrap(inputs[self.in_level_b])

        if self.state.phase == "idle":
            if self.state.level_a > 0 and self.state.level_b > 0:
                self.state.phase = "request"
                self.state.sigma = 0.0

        if self.state.phase == "waiting_for_parts":
            if self.in_part_a in inputs:
                self.state.held_a = unwrap(inputs[self.in_part_a])

            if self.in_part_b in inputs:
                self.state.held_b = unwrap(inputs[self.in_part_b])

            if self.state.held_a is not None and self.state.held_b is not None:
                self.state.phase = "working"

                breakdown_time = INF

                if self.break_rate > 0:
                    breakdown_time = self.state.rng.expovariate(self.break_rate)

                self.state.will_break = breakdown_time < self.proc_time
                self.state.sigma = min(self.proc_time, breakdown_time)

        if self.state.phase == "waiting_for_repair" and self.in_repair in inputs:
            self.state.phase = "repairing"
            self.state.sigma = self.repair_time

        return self.state


    def timeAdvance(self):
        return self.state.sigma

    def outputFnc(self):
        if self.state.phase == "request":
            return {
                self.out_request_a : ["out_request_a"],
                self.out_request_b : ["out_request_b"],
            }

        if self.state.phase =="working":
            if self.state.will_break:
                return { self.out_repair_request : [self.machine_id] }
            else:
                product = ProductC(self.state.held_a, self.state.held_b)
                return { self.out_part : [product] }

        if self.state.phase == "repairing":
            return { self.out_repair_release : [self.machine_id]}

        return {}

    def intTransition(self):
        self.state.current_time += self.state.sigma

        if self.state.phase == "request":
            self.state.sigma = INF
            self.state.phase = "waiting_for_parts"

        elif self.state.phase == "working" and not self.state.will_break:
            self.state.time_working += self.state.sigma
            self.state.num_completed += 1
            self.state.phase = "idle"
            self.state.held_a = None
            self.state.held_b = None
            self.state.sigma = INF

        elif self.state.phase == "working" and self.state.will_break:
            self.state.time_working += self.state.sigma
            self.state.num_breakdowns += 1
            self.state.phase = "waiting_for_repair"
            self.state.sigma = INF

        elif self.state.phase == "repairing":
            self.state.time_repairing += self.state.sigma
            self.state.phase = "working"
            breakdown_time = INF
                        
            if self.break_rate > 0:
                breakdown_time = self.state.rng.expovariate(self.break_rate)
                        
            self.state.will_break = breakdown_time < self.proc_time
            self.state.sigma = min(self.proc_time, breakdown_time)

        if self.state.phase == "idle":
                    if self.state.level_a > 0 and self.state.level_b > 0:
                        self.state.phase = "request"
                        self.state.sigma = 0.0

        return self.state


    def confTransition(self, inputs):
        return default_conf(self, inputs)

    def get_statistics(self, simulation_time):
        return station_statistics(self.state, simulation_time)


class PoolState:
    def __init__(self, available):
        self.available = available
        self.waiting = []
        self.phase = "idle"
        self.sigma = INF
        self.current_time = 0.0
        self.resting = []

    def __repr__(self):
        return f"PoolState(free={self.available}, waiting={self.waiting}, phase={self.phase})"


class RepairPool(AtomicDEVS):
    """
    Shared repair crew.

    Under FIFO, requests are served in arrival order. Requests that arrive at
    the same simulation time are ordered by FIFO_TIE.
    Under priority, every waiting request is ordered by PRIORITY.
    A repairman who has just been released waits rest_delay before the next
    assignment. Send the assignment on out_repair_{machine_id}; do not send it
    from inside extTransition.
    """

    def __init__(self, num_repairmen=4, rest_delay=1.0, policy=RepairPolicy.FIFO):
        super().__init__("RepairPool")
        if num_repairmen < 0:
            raise ValueError("num_repairmen cannot be negative")
        if rest_delay < 0:
            raise ValueError("rest_delay cannot be negative")
        self.rest_delay = rest_delay
        self.policy = normalize_policy(policy)
        self.in_request = {}
        self.in_finished = {}
        self.out_repair = {}
        for machine in FIFO_TIE:
            self.in_request[machine] = self.addInPort(f"in_request_{machine}")
            self.in_finished[machine] = self.addInPort(f"in_finished_{machine}")
            self.out_repair[machine] = self.addOutPort(f"out_repair_{machine}")
        self.state = PoolState(num_repairmen)

    def extTransition(self, inputs):
        self.state.current_time += self.elapsed
        if self.state.sigma < INF:
            self.state.sigma = max(0.0, self.state.sigma - self.elapsed)

        for machine in self.in_request:
            if self.in_request[machine] in inputs:
                self.state.waiting.append((self.state.current_time, machine))

        for machine in self.in_finished:
            if self.in_finished[machine] in inputs:
                self.state.resting.append(self.state.current_time + self.rest_delay)

        if self.state.available > 0 and len(self.state.waiting) > 0:
            self.state.phase = "assign"
            self.state.sigma = 0.0

        elif len(self.state.resting) > 0:
            self.state.phase = "resting"
            self.state.sigma = max(0.0, min(self.state.resting) - self.state.current_time)

        else:
            self.state.phase = "idle"
            self.state.sigma = INF

        return self.state

    def _next_request(self):
        selected = self.state.waiting[0]

        for request in self.state.waiting:
            if self.policy == RepairPolicy.FIFO:
                if request[0] < selected[0]:
                    selected = request

                elif request[0] == selected[0]:
                    if FIFO_TIE.index(request[1]) < FIFO_TIE.index(selected[1]):
                        selected = request

            elif self.policy == RepairPolicy.PRIORITY:
                if PRIORITY.index(request[1]) < PRIORITY.index(selected[1]):
                    selected = request

        return selected

    def timeAdvance(self):
        return self.state.sigma

    def outputFnc(self):
        if self.state.phase == "assign":
            arrival_time, machine = self._next_request()
            return {self.out_repair[machine]: [machine]}

        return {}

    def intTransition(self):
        self.state.current_time += self.state.sigma

        if self.state.phase == "assign":
            self.state.waiting.remove(self._next_request())
            self.state.available -= 1

        elif self.state.phase == "resting":
            # make rested repairmen available again
            ready = [t for t in self.state.resting if t <= self.state.current_time]

            self.state.available += len(ready)

            self.state.resting = [t for t in self.state.resting if t > self.state.current_time]

        # schedule the next event
        if self.state.available > 0 and len(self.state.waiting) > 0:
            self.state.phase = "assign"
            self.state.sigma = 0.0

        elif len(self.state.resting) > 0:
            self.state.phase = "resting"
            self.state.sigma = max(0.0, min(self.state.resting) - self.state.current_time)

        else:
            self.state.phase = "idle"
            self.state.sigma = INF

        return self.state

    def confTransition(self, inputs):
        return default_conf(self, inputs)
