"""Coupled production line with two dedicated ovens (dual-oven extension).

Same line as ../system.py, except that the shared oven is replaced by two
dedicated ovens, each a plain Machine:
    queue 1 -> oven A -> queue 3   and   queue 2 -> oven B -> queue 4
There is no shared alternation any more. Everything else is unchanged.
"""

import random

from pypdevs.DEVS import CoupledDEVS

from atomicdevs import (
    Combiner,
    Generator,
    Machine,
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
        # Oven A takes the seed the shared oven gets in the main study; oven B
        # draws its seed last (below). So every other block gets the same random
        # numbers as in the main study, which keeps the comparison fair.
        oven_a = self.addSubModel(
            Machine("OvenA", "ovenA", oven_time, repair_time, break_rate, sub())
        )
        process_a = self.addSubModel(
            Machine("ProcessA", "processA", process_time, repair_time, break_rate, sub())
        )
        process_b = self.addSubModel(
            Machine("ProcessB", "processB", process_time, repair_time, break_rate, sub())
        )
        combiner = self.addSubModel(Combiner(combine_time, repair_time, break_rate, sub()))
        oven_b = self.addSubModel(
            Machine("OvenB", "ovenB", oven_time, repair_time, break_rate, sub())
        )
        pool = self.addSubModel(RepairPool(num_repairmen, rest_delay, repair_policy))
        sink = self.addSubModel(Sink(target_num))

        # Generators only push parts and never request
        self.connectPorts(generator_a.out_part, queue_1.in_part)
        self.connectPorts(generator_b.out_part, queue_2.in_part)

        # Dedicated ovens, wired like process A and B:
        # queue 1 -> oven A -> queue 3
        self.connectPorts(queue_1.out_level, oven_a.in_level)
        self.connectPorts(oven_a.out_request, queue_1.in_request)
        self.connectPorts(queue_1.out_part, oven_a.in_part)
        self.connectPorts(oven_a.out_part, queue_3.in_part)

        # queue 2 -> oven B -> queue 4
        self.connectPorts(queue_2.out_level, oven_b.in_level)
        self.connectPorts(oven_b.out_request, queue_2.in_request)
        self.connectPorts(queue_2.out_part, oven_b.in_part)
        self.connectPorts(oven_b.out_part, queue_4.in_part)

        # Queues of processes
        self.connectPorts(queue_3.out_level, process_a.in_level)
        self.connectPorts(process_a.out_request, queue_3.in_request)
        self.connectPorts(queue_3.out_part, process_a.in_part)

        self.connectPorts(queue_4.out_level, process_b.in_level)
        self.connectPorts(process_b.out_request, queue_4.in_request)
        self.connectPorts(queue_4.out_part, process_b.in_part)

        # Machines push finished parts downstream
        self.connectPorts(process_a.out_part, queue_5.in_part)
        self.connectPorts(process_b.out_part, queue_6.in_part)

        # Queues of the combiner
        self.connectPorts(queue_5.out_level, combiner.in_level_a)
        self.connectPorts(combiner.out_request_a, queue_5.in_request)
        self.connectPorts(queue_5.out_part, combiner.in_part_a)

        self.connectPorts(queue_6.out_level, combiner.in_level_b)
        self.connectPorts(combiner.out_request_b, queue_6.in_request)
        self.connectPorts(queue_6.out_part, combiner.in_part_b)

        # Combiner -> queue 7 -> sink
        self.connectPorts(combiner.out_part, queue_7.in_part)

        self.connectPorts(queue_7.out_level, sink.in_level)
        self.connectPorts(sink.out_request, queue_7.in_request)
        self.connectPorts(queue_7.out_part, sink.in_part)

        # Every station <-> repair pool
        # The pool has one request/finished/repair port per station
        stations = {
            "ovenA": oven_a,
            "ovenB": oven_b,
            "processA": process_a,
            "processB": process_b,
            "combiner": combiner,
        }
        for machine_id, station in stations.items():
            self.connectPorts(station.out_repair_request, pool.in_request[machine_id])  # request a repairman
            self.connectPorts(station.out_repair_release, pool.in_finished[machine_id])  # repair done, take him back
            self.connectPorts(pool.out_repair[machine_id], station.in_repair)  # here's a repairman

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
        self.oven_a = oven_a
        self.oven_b = oven_b
        self.process_a = process_a
        self.process_b = process_b
        self.combiner = combiner
        self.pool = pool
        self.sink = sink
        self.repair_policy = repair_policy
        self.stations = {
            "ovenA": oven_a,
            "ovenB": oven_b,
            "processA": process_a,
            "processB": process_b,
            "combiner": combiner,
        }

    def select(self, imm_children):
        """
        Classic DEVS calls this when more than one component is imminent.
        Return the one that fires now.

        Fire every other imminent block before the repair pool, so that all
        repair requests and releases happening at this instant have reached
        the pool before it assigns a repairman
        """
        for child in imm_children:
            if child is not self.pool:
                return child

        return self.pool
