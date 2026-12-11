"""Coupled production line for the shared oven.

Create the blocks here. The couplings, and which block fires when several
are scheduled at the same instant, are left to you. The extension tasks
(a second oven, spoilage, finite queues) are not part of this starter:
add the blocks and ports those need yourself.
"""

import random

from pypdevs.DEVS import CoupledDEVS

from atomicdevs import (
    Combiner,
    Generator,
    Machine,
    Oven,
    Queue,
    RepairPolicy,
    RepairPool,
    Sink,
    normalize_policy,
)


class ProductionLine(CoupledDEVS):
    def __init__(
        self,
        seed=0,
        target_num=500,
        arrival_rate=1.0 / 600.0,
        oven_time=180.0,
        process_time=300.0,
        combine_time=240.0,
        repair_time=600.0,
        rest_delay=1.0,
        break_rate=0.0,
        num_repairmen=4,
        repair_policy=RepairPolicy.FIFO,
    ):
        super().__init__("ProductionLine")
        repair_policy = normalize_policy(repair_policy)

        # One random stream per block, drawn in this fixed order.
        master = random.Random(seed)
        sub = lambda: master.randrange(1 << 31)

        generator_a = self.addSubModel(Generator("GeneratorA", "A", sub(), arrival_rate))
        generator_b = self.addSubModel(Generator("GeneratorB", "B", sub(), arrival_rate))
        queue_1 = self.addSubModel(Queue("Queue1"))
        queue_2 = self.addSubModel(Queue("Queue2"))
        queue_3 = self.addSubModel(Queue("Queue3"))
        queue_4 = self.addSubModel(Queue("Queue4"))
        queue_5 = self.addSubModel(Queue("Queue5"))
        queue_6 = self.addSubModel(Queue("Queue6"))
        queue_7 = self.addSubModel(Queue("Queue7"))
        oven = self.addSubModel(Oven(oven_time, repair_time, break_rate, sub()))
        process_a = self.addSubModel(
            Machine("ProcessA", "processA", process_time, repair_time, break_rate, sub())
        )
        process_b = self.addSubModel(
            Machine("ProcessB", "processB", process_time, repair_time, break_rate, sub())
        )
        combiner = self.addSubModel(Combiner(combine_time, repair_time, break_rate, sub()))
        pool = self.addSubModel(RepairPool(num_repairmen, rest_delay, repair_policy))
        sink = self.addSubModel(Sink(target_num))

        # TODO: couple the shared-oven line.
        # Generator A feeds queue 1 and generator B feeds queue 2.
        # The oven pulls from queues 1 and 2. Heated A goes to queue 3 and heated B to queue 4.
        # Process A pulls from queue 3 into queue 5. Process B pulls from queue 4 into queue 6.
        # The combiner pulls from queues 5 and 6 and pushes C into queue 7. The sink pulls from queue 7.
        # Each station asks the repair pool for a repairman and sends that repairman back;
        # the pool's assignment returns to the station's in_repair port.

        self.generator_a = generator_a
        self.generator_b = generator_b
        self.queues = {
            "1": queue_1,
            "2": queue_2,
            "3": queue_3,
            "4": queue_4,
            "5": queue_5,
            "6": queue_6,
            "7": queue_7,
        }
        self.oven = oven
        self.process_a = process_a
        self.process_b = process_b
        self.combiner = combiner
        self.pool = pool
        self.sink = sink
        self.repair_policy = repair_policy
        self.stations = {
            "oven": oven,
            "processA": process_a,
            "processB": process_b,
            "combiner": combiner,
        }

    def select(self, imm_children):
        """
        Classic DEVS calls this when more than one component is imminent.
        Return the one that fires now.

        TODO: the repair pool assigns a repairman from the requests it has
        already received. A request or a release that is imminent at this same
        instant has to reach the pool first. Do not rely on the component names
        to produce that order.
        """
        return imm_children[0]
