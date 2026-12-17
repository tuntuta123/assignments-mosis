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

# Used when the line is built with two dedicated ovens (dual-oven layout):
# they take the place of the shared oven in both orders.
DUAL_FIFO_TIE = ("ovenA", "ovenB", "processA", "processB", "combiner")
DUAL_PRIORITY = ("ovenA", "ovenB", "combiner", "processA", "processB")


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
        # Finite-capacity extension: parts dropped because the queue was full
        # (only queues 1 and 2, which are fed by the generators)
        self.discarded = 0
        self.pending = False
        self.phase = "announce"
        self.sigma = 0.0
        self.current_time = 0.0
        # Area under the length-versus-time curve. Update it when simulated time advances.
        self.total_area = 0.0

    def __repr__(self):
        return f"QueueState(n={len(self.parts)}, pending={self.pending}, phase={self.phase})"


class Queue(AtomicDEVS):
    """
    FIFO queue.

    Finite-capacity extension: the queue holds at most `capacity` parts
    (INF = unbounded, as in the main study). Together with out_level it
    announces out_space, the number of free places, so that the station in
    front of it knows when it may push a part. A queue fed by a generator
    (drop_when_full=True) drops a part that arrives while it is full and counts
    it in state.discarded: the generator itself may not be changed.

    Announce out_level once at the start (the initial length is 0) and again
    whenever the length changes. Remember at most one downstream request.
    When a request is waiting and the queue is non-empty, serve the head with
    time advance 0. That output carries the head on out_part and the length
    after the departure on out_level.
    """

    def __init__(self, name, capacity=INF, drop_when_full=False):
        super().__init__(name)
        self.capacity = capacity
        self.drop_when_full = drop_when_full
        self.in_part = self.addInPort("in_part")
        self.in_request = self.addInPort("in_request")
        self.out_part = self.addOutPort("out_part")
        self.out_level = self.addOutPort("out_level")
        # new port: free places, sent to the station that pushes into this queue
        self.out_space = self.addOutPort("out_space")
        self.state = QueueState()

    def extTransition(self, inputs):
        self.state.total_area += len(self.state.parts) * self.elapsed
        self.state.current_time += self.elapsed

        if self.in_part in inputs:
            part = unwrap(inputs[self.in_part])
            if len(self.state.parts) < self.capacity:
                self.state.parts.append(part)
                self.state.phase = "announce"
                self.state.sigma = 0.0
            elif self.drop_when_full:
                # a generator emitted into a full queue: the emission is lost
                self.state.discarded += 1
            else:
                raise RuntimeError(f"{self.name}: a station pushed a part into a full queue")

        if self.in_request in inputs:
            self.state.pending = True

        if self.state.pending == True and len(self.state.parts) > 0:
            self.state.phase = "serve"
            self.state.sigma = 0.0

        return self.state

    def timeAdvance(self):
        return self.state.sigma

    def outputFnc(self):
        if self.state.phase == "announce":
            return {
                self.out_level: [len(self.state.parts)],
                self.out_space: [self.capacity - len(self.state.parts)],
            }

        if self.state.phase == "serve":
            return {
                self.out_part: [self.state.parts[0]],
                self.out_level: [len(self.state.parts) - 1],
                self.out_space: [self.capacity - (len(self.state.parts) - 1)],
            }

        return {}

    def intTransition(self):
        if self.state.phase == "serve":
            self.state.parts.pop(0)
            self.state.pending = False

        self.state.phase = "idle"
        self.state.sigma = INF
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
        # Finite-capacity extension: free places in the downstream queue,
        # time spent blocked, and parts discarded after blocking too long
        self.space = INF
        self.time_blocked = 0.0
        self.discarded = {"A": 0, "B": 0}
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

    Finite-capacity extension: the machine only sends a finished part when the
    downstream queue has space (in_space). Otherwise it keeps the part in the
    phase "blocked" and sends it as soon as space is announced. If it stays
    blocked longer than block_limit seconds, the part is discarded.
    """

    def __init__(self, name, machine_id, proc_time, repair_time, break_rate, seed,
                 block_limit=INF):
        super().__init__(name)
        self.machine_id = machine_id
        self.proc_time = proc_time
        self.repair_time = repair_time
        self.break_rate = break_rate
        self.block_limit = block_limit
        self.in_level = self.addInPort("in_level")
        self.in_part = self.addInPort("in_part")
        self.in_repair = self.addInPort("in_repair")
        self.in_space = self.addInPort("in_space")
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
        elif self.state.phase == "blocked":
            self.state.time_blocked += self.elapsed

        if self.state.sigma < INF:
            self.state.sigma = max(0.0, self.state.sigma - self.elapsed)

        if self.in_level in inputs:
            self.state.level = unwrap(inputs[self.in_level])

        if self.in_space in inputs:
            self.state.space = unwrap(inputs[self.in_space])

        # a blocked part can leave as soon as the downstream queue has space
        if self.state.phase == "blocked" and self.state.space > 0:
            self.state.phase = "unblock"
            self.state.sigma = 0.0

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
            elif self.state.space > 0:
                return {self.out_part: [self.state.held]}
            # downstream queue is full: send nothing, the machine blocks

        if self.state.phase == "unblock":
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
            self.state.num_completed += 1
            if self.state.space > 0:
                self._part_sent()
            else:
                # downstream queue is full: keep the part, wait for space
                self.state.phase = "blocked"
                self.state.sigma = self.block_limit

        elif self.state.phase == "unblock":
            self._part_sent()

        elif self.state.phase == "blocked":
            # blocked for block_limit seconds: the part is discarded
            self.state.time_blocked += self.state.sigma
            self.state.discarded[self.state.held.kind] += 1
            self.state.held = None
            self.state.phase = "idle"
            self.state.sigma = INF

        elif self.state.phase == "request":
            self.state.phase = "waiting_for_part"
            self.state.sigma = INF

        if self.state.phase == "idle" and self.state.level > 0:
            self.state.phase = "request"
            self.state.sigma = 0.0

        return self.state

    def _part_sent(self):
        """The finished part was sent downstream: one place less there."""
        self.state.held = None
        self.state.space -= 1  # the queue confirms with its next out_space
        self.state.phase = "idle"
        self.state.sigma = INF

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
        # Finite-capacity extension: free places in queue 3 (A) and queue 4 (B)
        self.space_a = INF
        self.space_b = INF
        self.time_blocked = 0.0
        self.discarded = {"A": 0, "B": 0}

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

    Finite-capacity extension: blocking works as for Machine. A heated A waits
    for space in queue 3 (in_space_a), a heated B for space in queue 4
    (in_space_b).
    """

    def __init__(self, proc_time, repair_time, break_rate, seed, block_limit=INF):
        super().__init__("Oven")
        self.machine_id = "oven"
        self.proc_time = proc_time
        self.repair_time = repair_time
        self.break_rate = break_rate
        self.block_limit = block_limit
        self.in_level_a = self.addInPort("in_level_a")
        self.in_level_b = self.addInPort("in_level_b")
        self.in_part_a = self.addInPort("in_part_a")
        self.in_part_b = self.addInPort("in_part_b")
        self.in_repair = self.addInPort("in_repair")
        self.in_space_a = self.addInPort("in_space_a")
        self.in_space_b = self.addInPort("in_space_b")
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
        elif self.state.phase == "blocked":
            self.state.time_blocked += self.elapsed

        if self.in_level_a in inputs:
            self.state.level_a = unwrap(inputs[self.in_level_a])

        if self.in_level_b in inputs:
            self.state.level_b = unwrap(inputs[self.in_level_b])

        if self.in_space_a in inputs:
            self.state.space_a = unwrap(inputs[self.in_space_a])

        if self.in_space_b in inputs:
            self.state.space_b = unwrap(inputs[self.in_space_b])

        # a blocked part can leave as soon as its queue has space
        if self.state.phase == "blocked" and self._space_for_held() > 0:
            self.state.phase = "unblock"
            self.state.sigma = 0.0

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
            
        if self.state.phase == "working" and self.state.will_break:
            return {self.out_repair_request : [self.machine_id] }

        # finished, or unblocked: send the part only if its queue has space
        if self.state.phase in ("working", "unblock") and self._space_for_held() > 0:
            if self.state.held.kind == "A":
                return {self.out_part_a : [self.state.held] }
            return {self.out_part_b : [self.state.held] }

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
            if self._space_for_held() > 0:
                self._part_sent()
            else:
                # the queue for this kind is full: keep the part, wait for space
                self.state.phase = "blocked"
                self.state.sigma = self.block_limit

        elif self.state.phase == "unblock":
            self._part_sent()

        elif self.state.phase == "blocked":
            # blocked for block_limit seconds: the part is discarded
            self.state.time_blocked += self.state.sigma
            self.state.discarded[self.state.held.kind] += 1
            self.state.held = None
            self.state.phase = "idle"
            self.state.sigma = INF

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

    def _space_for_held(self):
        """Free places in the queue the held part goes to."""
        return self.state.space_a if self.state.held.kind == "A" else self.state.space_b

    def _part_sent(self):
        """The heated part was sent downstream: one place less there."""
        if self.state.held.kind == "A":
            self.state.space_a -= 1
        else:
            self.state.space_b -= 1
        self.state.held = None
        self.state.phase = "idle"
        self.state.sigma = INF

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
        # Finite-capacity extension: free places in queue 7
        self.space = INF
        self.time_blocked = 0.0
        self.discarded = {"C": 0}

    def __repr__(self):
        return f"CombinerState(phase={self.phase}, held=({self.held_a}, {self.held_b}))"


class Combiner(AtomicDEVS):
    """
    Assembles one C from one processed A and one processed B.

    Request from both upstream queues in the same output, or from neither.
    Do not request while one of those queues is empty, and do not keep one
    part while waiting for the other queue to become non-empty.
    The finished C leaves on out_part. Breakdowns and repairs follow Machine.

    Finite-capacity extension: blocking works as for Machine, waiting for
    space in queue 7 (in_space). The assignment gives no limit for the
    combiner, so by default it waits as long as needed (block_limit = INF).
    """

    def __init__(self, proc_time, repair_time, break_rate, seed, block_limit=INF):
        super().__init__("Combiner")
        self.machine_id = "combiner"
        self.proc_time = proc_time
        self.repair_time = repair_time
        self.break_rate = break_rate
        self.block_limit = block_limit
        self.in_level_a = self.addInPort("in_level_a")
        self.in_level_b = self.addInPort("in_level_b")
        self.in_part_a = self.addInPort("in_part_a")
        self.in_part_b = self.addInPort("in_part_b")
        self.in_repair = self.addInPort("in_repair")
        self.in_space = self.addInPort("in_space")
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
        elif self.state.phase == "blocked":
            self.state.time_blocked += self.elapsed

        if self.in_level_a in inputs:
            self.state.level_a = unwrap(inputs[self.in_level_a])

        if self.in_level_b in inputs:
            self.state.level_b = unwrap(inputs[self.in_level_b])

        if self.in_space in inputs:
            self.state.space = unwrap(inputs[self.in_space])

        # a blocked product can leave as soon as queue 7 has space
        if self.state.phase == "blocked" and self.state.space > 0:
            self.state.phase = "unblock"
            self.state.sigma = 0.0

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
            elif self.state.space > 0:
                product = ProductC(self.state.held_a, self.state.held_b)
                return { self.out_part : [product] }
            # queue 7 is full: send nothing, the combiner blocks

        if self.state.phase == "unblock":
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
            if self.state.space > 0:
                self._product_sent()
            else:
                # queue 7 is full: keep the parts, wait for space
                self.state.phase = "blocked"
                self.state.sigma = self.block_limit

        elif self.state.phase == "unblock":
            self._product_sent()

        elif self.state.phase == "blocked":
            # blocked for block_limit seconds: the product is discarded
            self.state.time_blocked += self.state.sigma
            self.state.discarded["C"] += 1
            self.state.held_a = None
            self.state.held_b = None
            self.state.phase = "idle"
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

    def _product_sent(self):
        """The product was sent to queue 7: one place less there."""
        self.state.space -= 1
        self.state.held_a = None
        self.state.held_b = None
        self.state.phase = "idle"
        self.state.sigma = INF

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

    def __init__(self, num_repairmen=4, rest_delay=1.0, policy=RepairPolicy.FIFO,
                 fifo_tie=FIFO_TIE, priority=PRIORITY):
        super().__init__("RepairPool")
        if num_repairmen < 0:
            raise ValueError("num_repairmen cannot be negative")
        if rest_delay < 0:
            raise ValueError("rest_delay cannot be negative")
        self.rest_delay = rest_delay
        self.policy = normalize_policy(policy)
        # stations and their orders; the dual-oven layout passes
        # DUAL_FIFO_TIE and DUAL_PRIORITY
        self.fifo_tie = tuple(fifo_tie)
        self.priority = tuple(priority)
        self.in_request = {}
        self.in_finished = {}
        self.out_repair = {}
        for machine in self.fifo_tie:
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
                    if self.fifo_tie.index(request[1]) < self.fifo_tie.index(selected[1]):
                        selected = request

            elif self.policy == RepairPolicy.PRIORITY:
                if self.priority.index(request[1]) < self.priority.index(selected[1]):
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
