from typing import Literal

RoleType = Literal["admin", "technician"]

DeviceStatusType = Literal[
    "active",
    "under_repair",
    "inactive",
    "retired",
    "decommissioned",
]

ProblemCategoryType = Literal[
    "hardware_failure",
    "firmware_software",
    "network_communication",
    "power_supply",
    "sensor_failure",
    "physical_damage",
    "other",
]

RepairStatusType = Literal[
    "pending",
    "in_progress",
    "completed",
    "failed",
    "need_replacement",
    "cancelled",
]

ActiveRepairStatusType = Literal[
    "pending",
    "in_progress",
    "completed",
    "failed",
    "need_replacement",
]

PhotoType = Literal["before", "after"]

PROBLEM_CATEGORY_LABELS: dict[str, str] = {
    "hardware_failure": "Hardware Failure",
    "firmware_software": "Firmware / Software",
    "network_communication": "Network / Communication",
    "power_supply": "Power Supply",
    "sensor_failure": "Sensor Failure",
    "physical_damage": "Physical Damage",
    "other": "Other",
}

REPAIR_STATUS_LABELS: dict[str, str] = {
    "pending": "Pending",
    "in_progress": "In Progress",
    "completed": "Completed",
    "failed": "Failed",
    "need_replacement": "Need Replacement",
    "cancelled": "Cancelled",
}
