"""
core/models.py — PDC Assistant Data Models
IEC 60947-2 / IEEE 242 compliant data structures
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Union


class EquipmentType(Enum):
    TRANSFORMER = "Transformer"
    GENERATOR   = "Generator"
    UPS         = "UPS"
    MOTOR       = "Motor"
    CABLE       = "Cable"
    STATIC_LOAD = "Static Load"
    PANEL       = "Panel/Busbar"


class DeviceType(Enum):
    ACB  = "ACB"
    MCCB = "MCCB"
    MCB  = "MCB"


class PathType(Enum):
    NORMAL    = "NORMAL"
    UPS       = "UPS"
    BYPASS    = "BYPASS"
    GENERATOR = "GENERATOR"


@dataclass
class LSIGSettings:
    Ir: float = 0.0
    Ir_mult: float = 1.0
    tr: float = 16.0
    I2t_mode: str = "IN"
    Isd: float = 0.0
    Isd_mult: float = 0.0
    tsd: float = 0.4
    Ii: Union[float, str] = "OFF"
    Ii_mult: Union[float, str] = "OFF"
    Ig: float = 0.0
    Ig_mult: float = 0.3
    tg: float = 0.3
    flags: list = field(default_factory=list)
    calculation_log: list = field(default_factory=list)
    constraints_passed: bool = True
    selectivity_results: list = field(default_factory=list)


@dataclass
class ProtectiveDevice:
    device_type: DeviceType = DeviceType.ACB
    make: str = "Schneider Electric"
    model: str = "Masterpact MTZ2"
    trip_unit: str = "Micrologic 6.0"
    rated_current_In: float = 1000.0
    Icu: float = 65.0
    Icw: float = 65.0
    has_ZSI: bool = False
    recommended_settings: Optional[LSIGSettings] = None


@dataclass
class Equipment:
    id: str = ""
    name: str = ""
    equipment_type: EquipmentType = EquipmentType.STATIC_LOAD
    params: dict = field(default_factory=dict)
    protective_device: Optional[ProtectiveDevice] = None
    node_id: str = ""


@dataclass
class Node:
    id: str = ""
    name: str = ""
    level: int = 0
    equipment: Optional[Equipment] = None
    upstream_node_id: Optional[str] = None
    downstream_node_ids: list = field(default_factory=list)
    Isc_max_kA: float = 0.0
    Isc_min_kA: float = 0.0


@dataclass
class Route:
    id: str = ""
    name: str = ""
    nodes: list = field(default_factory=list)
    path_type: str = "NORMAL"


@dataclass
class Project:
    id: str = "proj_1"
    name: str = "New PDC Project"
    description: str = ""
    routes: list = field(default_factory=list)
    nodes: dict = field(default_factory=dict)
