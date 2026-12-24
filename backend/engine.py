"""
Thread-safe wrapper around pan324/anno1800_seedfinder's reverse-engineered
Anno 1800 map generator and C Mersenne Twister / seed finder DLL.
"""

from __future__ import annotations

import os
import pickle
import random
import re
import threading
from copy import copy, deepcopy
from ctypes import CDLL, POINTER, Structure, c_float, c_int, c_int8, c_int16, c_int32, c_uint32, c_void_p
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .i18n import api_error, famous_seed_text, gallery_source, normalize_lang, region_title
from .paths import RESOURCE_DIR

DATA_DIR = RESOURCE_DIR / "seedfinder_data"

MAPTYPES = ["Archipelago", "Atoll", "Corners", "Arc", "Snowflake"]
SIZES = ["Small", "Medium", "Large"]
DIFFS = {"Normal": 1, "Hard": 2}
REGIONS = {"-": 1, "Moderate": 2, "Colony01": 4, "Arctic": 8, "Africa": 16}
GAMEMODES = {
    "SandboxSingleplayer": 1,
    "SandboxMultilayer": 2,
    "CampaignMode": 4,
}

# Buildable land tile counts (excluding harbor/coast) from anno1800_seedfinder
OLD_SCORES: dict[str, int] = {
    "L1": 29977, "L2": 27159, "L3": 26100, "L4": 30583, "L5": 28267,
    "L6": 30004, "L7": 29693, "L8": 28213, "L9": 26862, "L10": 29964,
    "L11": 29178, "L12": 29572, "L13": 29658, "L14": 28431, "CI": 27959,
    "M1": 11268, "M2": 13784, "M3": 15340, "M4": 15972, "M5": 15992,
    "M6": 15761, "M7": 14788, "M8": 15270, "M9": 12611,
    "S1": 2066, "S2": 2663, "S3": 3741, "S4": 2579, "S5": 3539,
    "S6": 3035, "S7": 2056, "S8": 1573, "S9": 2422, "S10": 3392,
    "S11": 1747, "S12": 3495,
    "L1R": 28494, "L2R": 26000, "L3R": 24804, "L4R": 29521, "L5R": 27359,
    "L6R": 28986, "L7R": 28055, "L8R": 26468, "L9R": 24664, "L10R": 25970,
    "L11R": 27791, "L12R": 28232, "L13R": 27666, "L14R": 25753, "CIR": 26390,
    "M1R": 10563, "M2R": 12827, "M3R": 14430, "M4R": 15184, "M5R": 15570,
    "M6R": 14952, "M7R": 13858, "M8R": 14268, "M9R": 11743,
}

NEW_SCORES: dict[str, int] = {
    "L1": 26170, "L2": 28281, "L3": 28001, "L4": 28420, "L5": 27257,
    "L6": 20870, "L7": 20389, "L8": 31806,
    "M1": 13560, "M2": 12694, "M3": 16118, "M4": 14733, "M5": 15003,
    "M6": 15158, "M7": 14959, "M8": 15277, "M9": 12880, "M10": 14036,
    "S1": 1926, "S2": 2194, "S3": 2180, "S4": 3092, "S5": 5052,
    "S6": 7480, "S7": 3376,
    "L1R": 23144, "L2R": 24662, "L3R": 24602, "L4R": 24528, "L5R": 23435,
    "L6R": 18444, "L7R": 18728, "L8R": 30591,
    "M1R": 11918, "M2R": 11346, "M3R": 13416, "M4R": 12323, "M5R": 12815,
    "M6R": 13418, "M7R": 11742, "M8R": 14141, "M9R": 12351, "M10R": 12857,
}

ALL_OLD_RIVERS = [k for k in OLD_SCORES if k.endswith("R")]
ALL_NEW_RIVERS = [k for k in NEW_SCORES if k.endswith("R")]

NPC_META: dict[str, dict[str, str]] = {
    "NPC_02": {
        "name": "Sir Archibald Blake",
        "role": "trader",
        "portrait": "NPC_02.png",
        "island_pic": "moderate_3rdparty02_01.png",
    },
    "NPC_07": {
        "name": "Eli Bleakworth",
        "role": "trader",
        "portrait": "NPC_07.png",
        "island_pic": "moderate_3rdparty07_01.png",
    },
    "NPC_08": {
        "name": "Madame Kahina",
        "role": "trader",
        "portrait": "NPC_08.png",
        "island_pic": "moderate_3rdparty08_01.png",
    },
    "NPC_05": {
        "name": "Isabel Sarmento",
        "role": "trader",
        "portrait": "NPC_05.png",
        "island_pic": "colony01_3rdparty05_01.png",
    },
    "Pirate_OLD": {
        "name": "Anne Harlow",
        "role": "pirate",
        "portrait": "NPC_03.png",
        "island_pic": "moderate_3rdparty03_01.png",
    },
    "Pirate_NEW": {
        "name": "Jean La Fortune",
        "role": "pirate",
        "portrait": "NPC_04.png",
        "island_pic": "colony01_3rdparty04_01.png",
    },
}

FAMOUS_SEEDS: list[dict[str, Any]] = [
    {"seed": 1707095715, "label": "#1 Max byggyta (Corners, Flodfri)", "note": "Högst rankade flodfria seedet i Corners med gigantiska L4/L6/L1-öar."},
    {"seed": 392667587, "label": "#2 Corners Elit (Flodfri)", "note": " Extremt stora och jämna öar i både Gamla världen och Cape Trelawney."},
    {"seed": 975, "label": "Klassiker: Seed 975", "note": "Ett av Anno 1800-communityns mest spelade och delade kart-seeds genom tiderna."},
    {"seed": 1800, "label": "Jubileums-seed: 1800", "note": "Spelets eget titelnummer – kul och välbalanserad ö-fördelning."},
    {"seed": 12345, "label": "Klassiker: 12345", "note": "Populärt beauty-building-seed från Reddit & Anno-wikin."},
    {"seed": 7891, "label": "Klassiker: 7891", "note": "Känt community-seed med fina kluster runt mitten av kartan."},
    {"seed": 25047, "label": "Seedfinder Demo: 25047", "note": "Referens-seedet från pan324:s ursprungliga Seed Visualizer."},
    {"seed": 1404, "label": "Nostalgi: Anno 1404", "note": "Hyllning till klassikern Anno 1404."},
    {"seed": 1190379521, "label": "#3 Corners Flodfri", "note": "Topprankad värld helt utan floder i alla tre regioner."},
    {"seed": 646735498, "label": "#4 Corners Flodfri", "note": "Mycket hög andel stora öar med platta kuster för hamnbyggen."},
    {"seed": 424242, "label": "Community: 424242", "note": "Omtyckt seed för symmetriska handelsrutter."},
    {"seed": 2070, "label": "Anno 2070", "note": "Hyllning till framtids-Annot."},
]


class Slot(Structure):
    _fields_ = [
        ("size", c_int8),
        ("id", c_int8),
        ("actualid", c_int16),
    ]


class WorldStruct(Structure):
    _fields_ = [
        ("slots", POINTER(Slot)),
        ("starter", c_int),
        ("npc", c_int),
        ("pirate", c_int),
        ("n", c_int),
    ]


# Load C DLL once and guard global MT state with a lock
DLL_LOCK = threading.Lock()
_dll_path = str(DATA_DIR / "src" / "findseed.dll")
_dll = CDLL(_dll_path)

_dll.seed.argtypes = [c_uint32]
_dll.draw.restype = c_uint32
_dll.randint.argtypes = [c_uint32]
_dll.randint.restype = c_uint32
_dll.shuffle.argtypes = [c_void_p, c_uint32]
_dll.mti.restype = c_uint32

_dll.find.restype = c_int32
_dll.find.argtypes = [
    c_uint32, c_uint32, c_uint32, c_void_p,
    c_float, c_uint32,
    c_uint32, c_uint32, c_uint32, c_uint32,
    c_void_p, c_uint32, c_void_p, c_uint32, c_void_p, c_uint32,
    c_void_p, c_uint32, c_void_p, c_uint32, c_void_p, c_uint32,
    *[POINTER(WorldStruct) for _ in range(5)], c_uint32,
]


@dataclass(frozen=True)
class MapConfig:
    maptype: str = "Corners"
    mapsize: str = "Large"
    islandsize: str = "Large"
    difficulty: str = "Normal"
    gamemode: str = "SandboxSingleplayer"
    dlc12: bool = True
    oldworldnpcs: int = 2
    oldworldpirate: int = 1
    newworldnpcs: int = 1
    newworldpirate: int = 1

    def normalized(self) -> "MapConfig":
        mt = self.maptype if self.maptype in MAPTYPES else "Corners"
        gm = self.gamemode if self.gamemode in GAMEMODES else "SandboxSingleplayer"
        ms = self.mapsize if self.mapsize in SIZES else "Large"
        if gm == "CampaignMode":
            # The campaign uses a fixed Large Archipelago Old World template
            mt = "Archipelago"
            ms = "Large"
        return MapConfig(
            maptype=mt,
            mapsize=ms,
            islandsize=self.islandsize if self.islandsize in SIZES else "Large",
            difficulty=self.difficulty if self.difficulty in DIFFS else "Normal",
            gamemode=gm,
            dlc12=bool(self.dlc12),
            oldworldnpcs=max(0, min(2, int(self.oldworldnpcs))),
            oldworldpirate=max(0, min(1, int(self.oldworldpirate))),
            newworldnpcs=max(0, min(1, int(self.newworldnpcs))),
            newworldpirate=max(0, min(1, int(self.newworldpirate))),
        )


class _CompatUnpickler(pickle.Unpickler):
    """Old pickles refer to numpy.core.* (pre-NumPy 2 path). Map that to numpy._core.*.

    The numpy.core shim package is not always bundled by PyInstaller, so remap the
    legacy module path explicitly; fall back to the original name for old NumPy.
    """

    def find_class(self, module: str, name: str):
        if module == "numpy.core" or module.startswith("numpy.core."):
            alt = "numpy._core" + module[len("numpy.core"):]
            try:
                return super().find_class(alt, name)
            except Exception:
                pass
        return super().find_class(module, name)


@lru_cache(maxsize=1)
def _load_raw_maps() -> dict[str, pd.DataFrame]:
    with open(DATA_DIR / "maps" / "pickle", "rb") as f:
        return _CompatUnpickler(f).load()


@lru_cache(maxsize=1)
def _load_map_bounds() -> dict[str, dict[str, Any]]:
    """Parse exact map xy size and playable area from maps/picklelog.txt."""
    bounds: dict[str, dict[str, Any]] = {}
    header_re = re.compile(
        r"^(\S+\.a7t)\s+xy:\((\d+),\s*(\d+)\),\s*playable:\((\d+),\s*(\d+),\s*(\d+),\s*(\d+)\)"
    )
    log_path = DATA_DIR / "maps" / "picklelog.txt"
    if log_path.exists():
        for line in log_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = header_re.match(line.strip())
            if m:
                bounds[m.group(1)] = {
                    "width": int(m.group(2)),
                    "height": int(m.group(3)),
                    "playable": (
                        int(m.group(4)),
                        int(m.group(5)),
                        int(m.group(6)),
                        int(m.group(7)),
                    ),
                }
    return bounds


@lru_cache(maxsize=1)
def _load_templates_df() -> pd.DataFrame:
    df = pd.read_csv(DATA_DIR / "templates" / "templates.csv")
    return df.fillna("")


@lru_cache(maxsize=32)
def _load_islands(region: str, difficulty: str, gamemode: str) -> list[pd.DataFrame]:
    result: list[pd.DataFrame] = []
    for fname in ("small.csv", "medium.csv", "large.csv"):
        df = pd.read_csv(DATA_DIR / "islands" / fname)
        mask = (
            (df["region"] & REGIONS[region]).astype(bool)
            & (df["diff"] & DIFFS[difficulty]).astype(bool)
            & (df["gamemode"] & GAMEMODES[gamemode]).astype(bool)
        )
        filtered = df.loc[mask].copy().set_index("shortname")
        result.append(filtered)
    return result


@lru_cache(maxsize=128)
def load_world_bundle(
    maptype: str,
    mapsize: str,
    islandsize: str,
    difficulty: str,
    gamemode: str,
    dlc12: bool,
) -> dict[str, Any]:
    iscampaign = gamemode == "CampaignMode"
    if iscampaign:
        maptype = "Archipelago"

    templates = _load_templates_df()
    sub = templates[
        templates["IslandSize"].apply(lambda x: islandsize in str(x).split(";"))
        & templates["TemplateSize"].apply(lambda x: mapsize in str(x).split(";"))
        & (templates["IsUsedByMapGenerator"].astype(bool))
        & (templates["Campaign"].astype(bool) == iscampaign)
    ]

    oldpaths = list(
        sub[sub["TemplateMapType"].apply(lambda x: maptype in str(x).split(";"))]["TemplateFilename"]
    )
    capepath = "data/dlc01/sessions/maps/sunken_treasures/moderate_continental_01/moderate_c_01.a7t"
    new_sub = sub[sub["TemplateRegion"].apply(lambda x: "Colony01" in str(x).split(";"))]
    newpaths = list(new_sub["EnlargedTemplateFilename"] if dlc12 else new_sub["TemplateFilename"])

    maps = _load_raw_maps()
    bounds = _load_map_bounds()

    old_path = oldpaths[0]
    oldworld = maps[old_path]
    cape = maps[capepath]
    newworlds = [maps[p] for p in newpaths]
    if len(newworlds) != 3:
        newworlds = [newworlds[0]] * 3
        newpaths = [newpaths[0]] * 3

    return {
        "old_path": old_path,
        "cape_path": capepath,
        "new_paths": newpaths,
        "oldworld": oldworld,
        "cape": cape,
        "newworlds": newworlds,
        "old_bounds": bounds.get(old_path, {"width": 2048, "height": 2048, "playable": (200, 200, 1848, 1848)}),
        "cape_bounds": bounds.get(capepath, {"width": 1920, "height": 1920, "playable": (190, 190, 1720, 1720)}),
        "new_bounds_list": [
            bounds.get(p, {"width": 2368 if dlc12 else 1856, "height": 2368 if dlc12 else 1856, "playable": (200, 200, 2150, 2150)})
            for p in newpaths
        ],
        "oldislands": _load_islands("Moderate", difficulty, gamemode),
        "newislands": _load_islands("Colony01", difficulty, gamemode),
    }


def _mt_randint(n: int) -> int:
    return int(_dll.randint(n))


def _mt_shuffle_inplace(items: list[Any]) -> None:
    n = len(items)
    permutations = np.arange(n, dtype=np.uint32)
    _dll.shuffle(permutations.ctypes.data, n)
    snapshot = copy(items)
    for i, j in enumerate(permutations):
        items[i] = snapshot[int(j)]


def _shuffle_df(df: pd.DataFrame) -> pd.DataFrame:
    ids = list(df.index)
    _mt_shuffle_inplace(ids)
    return df.loc[ids]


def _choose_islands_for_slots(
    slots: pd.DataFrame, allislands: list[pd.DataFrame]
) -> list[dict[str, Any]]:
    chosen: list[dict[str, Any]] = []
    for orig_slot_idx, slot in slots.iterrows():
        raw_slot_id = int(slot["id"])
        slotid = 0 if 3 <= raw_slot_id <= 4 else raw_slot_id
        slot_mask = 1 << slotid
        sz = int(slot["sz"])

        islands = allislands[sz]
        candidates = [
            (short_name, row)
            for short_name, row in islands.iterrows()
            if int(row["id"]) & slot_mask
        ]
        pick_idx = _mt_randint(len(candidates))
        short_name, island_row = candidates[pick_idx]
        rotation = _mt_randint(4)

        chosen.append(
            {
                "code": str(short_name),
                "kind": "island",
                "x": float(slot["x"]),
                "y": float(slot["y"]),
                "sz": sz,
                "slot_id": raw_slot_id,
                "is_starter": raw_slot_id == 1,
                "rotation": int(rotation),
                "path": str(island_row["path"]),
                "pic": str(island_row["path"]).split("/")[-1].replace(".a7m", ".png"),
                "has_river": str(short_name).endswith("R"),
                "order": int(orig_slot_idx),
            }
        )

        drop_names = [short_name]
        if sz > 0:
            partner = short_name[:-1] if str(short_name).endswith("R") else f"{short_name}R"
            if partner in islands.index:
                drop_names.append(partner)
        allislands[sz] = islands.drop(index=drop_names)

    return chosen


def _simulate_region_locked(
    seed: int,
    world_or_list: Any,
    bounds_or_list: Any,
    base_islands: list[pd.DataFrame],
    npccount: int,
    piratecount: int,
    hasblake: bool,
    is_old_world_style: bool,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Must be called while holding DLL_LOCK."""
    allislands = [df.copy() for df in base_islands]
    _dll.seed(int(seed) & 0xFFFFFFFF)

    if isinstance(world_or_list, list):
        if world_or_list[0] is not world_or_list[1]:
            idx = _mt_randint(len(world_or_list))
            slots = world_or_list[idx]
            bounds = bounds_or_list[idx]
        else:
            slots = world_or_list[0]
            bounds = bounds_or_list[0]
    else:
        slots = world_or_list
        bounds = bounds_or_list

    starters = _shuffle_df(slots[slots["id"] == 1])
    normals = slots[(slots["id"] == 0) & (slots["type"] == 1)]
    both = pd.concat([normals, starters])
    both = _shuffle_df(both)
    both = both.sort_values("id", kind="stable", ascending=False)

    chosen = _choose_islands_for_slots(both, allislands)

    def place_npcs(
        cand_slots: pd.DataFrame, npc_tokens: list[Any], party_id: int
    ) -> tuple[list[dict[str, Any]], pd.DataFrame]:
        _mt_shuffle_inplace(npc_tokens)
        if party_id == 3 and hasblake:
            npc_tokens.remove("02")
            npc_tokens = ["02"] + npc_tokens

        if len(npc_tokens) > len(cand_slots):
            return [], cand_slots

        shuffled_slots = _shuffle_df(cand_slots)
        taken = shuffled_slots.iloc[: len(npc_tokens)]
        rest_df = shuffled_slots.iloc[len(npc_tokens) :]
        rots = [_mt_randint(4) for _ in npc_tokens]

        placed_entries: list[dict[str, Any]] = []
        for (_, srow), tok, rot in zip(taken.iterrows(), npc_tokens, rots):
            if party_id == 4:
                meta_key = "Pirate_OLD" if is_old_world_style else "Pirate_NEW"
            else:
                meta_key = f"NPC_{tok}" if is_old_world_style else "NPC_05"
            meta = NPC_META[meta_key]
            placed_entries.append(
                {
                    "code": meta_key,
                    "name": meta["name"],
                    "kind": meta["role"],  # 'trader' or 'pirate'
                    "x": float(srow["x"]),
                    "y": float(srow["y"]),
                    "sz": 0,
                    "slot_id": party_id,
                    "is_starter": False,
                    "rotation": int(rot),
                    "pic": meta["island_pic"],
                    "portrait": meta["portrait"],
                    "has_river": False,
                    "tiles": 0,
                    "order": 999,
                }
            )
        return placed_entries, rest_df

    pirate_ids = list(range(piratecount))
    pirates_placed, rest = place_npcs(slots[slots["id"] == 4], pirate_ids, 4)

    npc_ids = ["08", "07"][:npccount]
    if hasblake:
        npc_ids = ["02"] + npc_ids
    npc_slots = pd.concat([slots[slots["id"] == 3], rest])
    npcs_placed, rest = place_npcs(npc_slots, npc_ids, 3)

    rest = _shuffle_df(rest)
    rest = rest.sort_values("id", kind="stable", ascending=False)
    rest_islands = _choose_islands_for_slots(rest, allislands)

    all_islands = sorted(chosen + rest_islands, key=lambda item: item["order"])
    score_table = OLD_SCORES if is_old_world_style else NEW_SCORES
    for isl in all_islands:
        isl["tiles"] = int(score_table.get(isl["code"], 0))

    return all_islands + pirates_placed + npcs_placed, bounds


def analyze_seed(seed: int, cfg: MapConfig, lang: str = "sv") -> dict[str, Any]:
    """Simulate Old World, Cape Trelawney, and New World for a single seed."""
    cfg = cfg.normalized()
    lang = normalize_lang(lang)
    seed = int(seed)
    if seed < 0 or seed > 2147483647:
        raise ValueError(api_error("seed_range", lang))

    bundle = load_world_bundle(
        cfg.maptype, cfg.mapsize, cfg.islandsize, cfg.difficulty, cfg.gamemode, cfg.dlc12
    )

    with DLL_LOCK:
        ow_items, ow_bounds = _simulate_region_locked(
            seed,
            bundle["oldworld"],
            bundle["old_bounds"],
            bundle["oldislands"],
            cfg.oldworldnpcs,
            cfg.oldworldpirate,
            hasblake=True,
            is_old_world_style=True,
        )
        cape_items, cape_bounds = _simulate_region_locked(
            seed,
            bundle["cape"],
            bundle["cape_bounds"],
            bundle["oldislands"],
            cfg.oldworldnpcs,
            cfg.oldworldpirate,
            hasblake=False,
            is_old_world_style=True,
        )
        nw_items, nw_bounds = _simulate_region_locked(
            seed,
            bundle["newworlds"],
            bundle["new_bounds_list"],
            bundle["newislands"],
            cfg.newworldnpcs,
            cfg.newworldpirate,
            hasblake=False,
            is_old_world_style=False,
        )

    def summarize_region(
        key: str, title: str, items: list[dict[str, Any]], bounds: dict[str, Any], continental: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        islands = [x for x in items if x["kind"] == "island"]
        npcs = [x for x in items if x["kind"] != "island"]
        tiles = sum(x["tiles"] for x in islands)
        rivers = sum(1 for x in islands if x["has_river"])
        large_c = sum(1 for x in islands if x["sz"] == 2)
        med_c = sum(1 for x in islands if x["sz"] == 1)
        small_c = sum(1 for x in islands if x["sz"] == 0)
        return {
            "key": key,
            "title": title,
            "bounds": bounds,
            "continental": continental,
            "tiles": tiles,
            "rivers": rivers,
            "counts": {"large": large_c, "medium": med_c, "small": small_c, "total": len(islands)},
            "islands": sorted(islands, key=lambda i: (-i["sz"], -i["tiles"], i["code"])),
            "npcs": npcs,
            "items": items,
        }

    # Crown Falls (moderate_c_01.png) occupies [1152..1920, 1152..1920] in Cape Trelawney
    cape_continental = {
        "name": "Crown Falls",
        "pic": "moderate_c_01.png",
        "x": 1536.0,
        "y": 1536.0,
        "rotation_ccw_deg": 90,
        "bonus_tiles": 64800,
    }
    # Manola (colony01_c_01.png) occupies [1600..2368, 1600..2368] when DLC 12 (New World Rising) is enabled
    nw_continental = (
        {
            "name": "Manola",
            "pic": "colony01_c_01.png",
            "x": 1984.0,
            "y": 1984.0,
            "rotation_ccw_deg": 0,
            "bonus_tiles": 39200,
        }
        if cfg.dlc12
        else None
    )

    ow_summary = summarize_region("old", region_title("old", lang), ow_items, ow_bounds, None)
    cape_summary = summarize_region("cape", region_title("cape", lang), cape_items, cape_bounds, cape_continental)
    nw_summary = summarize_region("new", region_title("new", lang), nw_items, nw_bounds, nw_continental)

    total_tiles = ow_summary["tiles"] + cape_summary["tiles"] + nw_summary["tiles"]
    weighted_score = round(ow_summary["tiles"] + cape_summary["tiles"] + 0.2 * nw_summary["tiles"])
    total_rivers = ow_summary["rivers"] + cape_summary["rivers"] + nw_summary["rivers"]

    return {
        "seed": seed,
        "config": {
            "maptype": cfg.maptype,
            "mapsize": cfg.mapsize,
            "islandsize": cfg.islandsize,
            "difficulty": cfg.difficulty,
            "gamemode": cfg.gamemode,
            "dlc12": cfg.dlc12,
            "oldworldnpcs": cfg.oldworldnpcs,
            "oldworldpirate": cfg.oldworldpirate,
            "newworldnpcs": cfg.newworldnpcs,
            "newworldpirate": cfg.newworldpirate,
        },
        "summary": {
            "total_tiles": total_tiles,
            "weighted_score": weighted_score,
            "old_tiles": ow_summary["tiles"],
            "cape_tiles": cape_summary["tiles"],
            "new_tiles": nw_summary["tiles"],
            "old_rivers": ow_summary["rivers"],
            "cape_rivers": cape_summary["rivers"],
            "new_rivers": nw_summary["rivers"],
            "total_rivers": total_rivers,
            "is_riverless": total_rivers == 0,
            "large_islands": ow_summary["counts"]["large"] + cape_summary["counts"]["large"] + nw_summary["counts"]["large"],
            "medium_islands": ow_summary["counts"]["medium"] + cape_summary["counts"]["medium"] + nw_summary["counts"]["medium"],
            "small_islands": ow_summary["counts"]["small"] + cape_summary["counts"]["small"] + nw_summary["counts"]["small"],
        },
        "regions": {
            "old": ow_summary,
            "cape": cape_summary,
            "new": nw_summary,
        },
    }


# --- Fast C DLL Seed Hunter support ---

def _count_draws(slots: pd.DataFrame, npcs: int, pirates: int) -> int:
    starters = slots[slots["id"] == 1]
    normals = slots[(slots["id"] == 0) & (slots["type"] == 1)]
    npcslots = slots[slots["id"] == 3]
    pirateslots = slots[slots["id"] == 4]

    def shuf(n: int) -> int:
        return max(0, n - 1)

    draws = shuf(len(starters))
    draws += shuf(len(starters) + len(normals))
    draws += 2 * (len(starters) + len(normals))
    draws += shuf(pirates) + shuf(len(pirateslots)) + pirates
    draws += shuf(npcs) + shuf(len(npcslots) + len(pirateslots) - pirates) + npcs
    rest = max(0, len(npcslots) + len(pirateslots) - npcs - pirates)
    draws += shuf(rest) + 2 * rest
    return draws


def _binarize_world(slots: pd.DataFrame) -> WorldStruct:
    normal = slots[(slots["id"] == 0) & (slots["type"] == 1)]
    starter = slots[slots["id"] == 1]
    npc = slots[slots["id"] == 3]
    pirate = slots[slots["id"] == 4]

    offsets = [0]
    nslots = sum(len(a) for a in (normal, starter, npc, pirate))
    bw = WorldStruct()
    bw.slots = (nslots * Slot)()

    idx = 0
    for arr in (normal, starter, npc, pirate):
        for _, d in arr.iterrows():
            raw_id = int(d["id"])
            did = 0 if raw_id in (3, 4) else raw_id
            bw.slots[idx] = (int(d["sz"]), 1 << did, raw_id)
            idx += 1
        offsets.append(offsets[-1] + len(arr))

    bw.starter = offsets[1]
    bw.npc = offsets[2]
    bw.pirate = offsets[3]
    bw.n = offsets[4]
    return bw


def _binarize_islands(
    islands: pd.DataFrame, unwanted: set[str], scores: dict[str, float]
) -> np.ndarray:
    raw = np.zeros(
        len(islands),
        dtype={
            "names": ["id", "picked", "unwanted", "rivershift", "score"],
            "formats": ["i1", "i1", "i1", "i1", "f4"],
        },
    )
    for i, (name, row) in enumerate(islands.iterrows()):
        sname = str(name)
        raw[i]["id"] = int(row["id"])
        if sname in unwanted:
            raw[i]["unwanted"] = 1
        if sname.endswith("R"):
            base_name = sname[:-1]
            if base_name in islands.index:
                j = int(islands.index.get_loc(base_name))
                shift = j - i
                raw[i]["rivershift"] = shift
                raw[j]["rivershift"] = -shift
        raw[i]["picked"] = 0
        raw[i]["score"] = float(scores.get(sname, 0.0))
    return raw


@lru_cache(maxsize=64)
def _load_precomputed_seeds(filename: str) -> list[int]:
    path = DATA_DIR / "seeds" / filename
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    seeds: list[int] = []
    for line in lines[1:]:
        s = line.strip()
        if s.isdigit():
            seeds.append(int(s))
    return seeds


def find_seeds_fast(
    cfg: MapConfig,
    mode: str = "top",
    no_rivers_old: bool = True,
    no_rivers_new: bool = True,
    limit: int = 12,
    page: int = 1,
    random_salt: int | None = None,
    lang: str = "sv",
) -> dict[str, Any]:
    """
    Retrieve seeds for the gallery:
    - mode == 'top': Uses precomputed 2.14B baseline if matching, else live C scan.
    - mode == 'random': Picks random seeds (using C fast-scan when river filters are active!).
    - mode == 'famous': Returns curated community seeds (filtered if requested).
    """
    cfg = cfg.normalized()
    lang = normalize_lang(lang)
    limit = max(1, min(48, int(limit)))
    page = max(1, int(page))

    if mode == "famous":
        items = []
        for entry in FAMOUS_SEEDS:
            info = analyze_seed(entry["seed"], cfg, lang=lang)
            if no_rivers_old and (info["summary"]["old_rivers"] > 0 or info["summary"]["cape_rivers"] > 0):
                continue
            if no_rivers_new and info["summary"]["new_rivers"] > 0:
                continue
            info["famous_label"], info["famous_note"] = famous_seed_text(entry, lang)
            items.append(info)
        return {
            "mode": "famous",
            "page": 1,
            "limit": len(items),
            "total_available": len(items),
            "source": gallery_source("famous", lang),
            "items": items,
        }

    # Check if a precomputed baseline file exists for top riverless search
    setting_name = f"{cfg.maptype}_{cfg.mapsize}_{cfg.islandsize}_{cfg.difficulty}_{cfg.gamemode}{'_dlc12' if cfg.dlc12 else ''}.txt"
    precomputed = _load_precomputed_seeds(setting_name)

    if mode == "top" and precomputed and no_rivers_old and no_rivers_new:
        # Score the top 400 precomputed seeds for exact NPC/pirate config (takes ~15 ms in C!)
        pool = precomputed[:600]
        scored = _score_seed_list_c(cfg, pool, no_rivers_old=True, no_rivers_new=True)
        scored.sort(key=lambda pair: -pair[1])
        start_idx = (page - 1) * limit
        chosen_seeds = [s for s, _ in scored[start_idx : start_idx + limit]]
        return {
            "mode": "top",
            "page": page,
            "limit": limit,
            "total_available": len(scored),
            "source": gallery_source("precomputed", lang, n=len(precomputed)),
            "items": [analyze_seed(s, cfg, lang=lang) for s in chosen_seeds],
        }

    # Live C DLL scan (works for ANY mapsize, difficulty, river preference, or random riverless gallery!)
    rng = random.Random(random_salt if random_salt is not None else os.urandom(8))

    if mode == "random" and not no_rivers_old and not no_rivers_new:
        chosen_seeds = [rng.randint(0, 2147483647) for _ in range(limit)]
        return {
            "mode": "random",
            "page": page,
            "limit": limit,
            "total_available": 2147483648,
            "source": gallery_source("random_all", lang),
            "items": [analyze_seed(s, cfg, lang=lang) for s in chosen_seeds],
        }

    if mode == "random" and precomputed and no_rivers_old and no_rivers_new:
        sample_count = min(limit, len(precomputed))
        chosen_seeds = rng.sample(precomputed, sample_count)
        return {
            "mode": "random",
            "page": page,
            "limit": limit,
            "total_available": len(precomputed),
            "source": gallery_source("random_precomputed", lang, n=len(precomputed)),
            "items": [analyze_seed(s, cfg, lang=lang) for s in chosen_seeds],
        }

    # Live C scan across seed space
    found_pairs = _live_c_scan(
        cfg=cfg,
        no_rivers_old=no_rivers_old,
        no_rivers_new=no_rivers_new,
        target_count=limit * page + (40 if mode == "top" else 0),
        randomize_start=(mode == "random"),
        rng=rng,
    )

    if mode == "top":
        found_pairs.sort(key=lambda x: -x[1])
        start_idx = (page - 1) * limit
        selected = [s for s, _ in found_pairs[start_idx : start_idx + limit]]
        source_label = gallery_source("live_top", lang)
    else:
        rng.shuffle(found_pairs)
        selected = [s for s, _ in found_pairs[:limit]]
        source_label = gallery_source("live_random", lang)

    return {
        "mode": mode,
        "page": page,
        "limit": limit,
        "total_available": len(found_pairs),
        "source": source_label,
        "items": [analyze_seed(s, cfg, lang=lang) for s in selected],
    }


def _build_c_context(cfg: MapConfig, no_rivers_old: bool, no_rivers_new: bool) -> tuple[list[Any], Any]:
    bundle = load_world_bundle(
        cfg.maptype, cfg.mapsize, cfg.islandsize, cfg.difficulty, cfg.gamemode, cfg.dlc12
    )
    unwanted_old = set(ALL_OLD_RIVERS) if no_rivers_old else set()
    unwanted_new = set(ALL_NEW_RIVERS) if no_rivers_new else set()
    weighted_new = {k: v * 0.2 for k, v in NEW_SCORES.items()}

    rold = _binarize_world(bundle["oldworld"])
    rcape = _binarize_world(bundle["cape"])
    rnews = [_binarize_world(w) for w in bundle["newworlds"]]

    rislands = [_binarize_islands(df, unwanted_old, OLD_SCORES) for df in bundle["oldislands"]]
    rislands_new = [_binarize_islands(df, unwanted_new, weighted_new) for df in bundle["newislands"]]

    olddraws = _count_draws(bundle["oldworld"], cfg.oldworldnpcs + 1, cfg.oldworldpirate)
    capedraws = _count_draws(bundle["cape"], cfg.oldworldnpcs, cfg.oldworldpirate)
    newdraws = max(_count_draws(w, cfg.newworldnpcs, cfg.newworldpirate) for w in bundle["newworlds"]) + 1
    maxdraws = max(olddraws, capedraws, newdraws)

    island_args: list[Any] = []
    for arr in rislands:
        island_args += [arr.ctypes.data, len(arr)]
    for arr in rislands_new:
        island_args += [arr.ctypes.data, len(arr)]

    fixedargs = [
        maxdraws,
        cfg.oldworldnpcs,
        cfg.oldworldpirate,
        cfg.newworldnpcs,
        cfg.newworldpirate,
        *island_args,
        rold,
        rcape,
        *rnews,
        1 if cfg.gamemode == "CampaignMode" else 3,
    ]
    # Return references so GC keeps ctypes buffers alive during the C call
    keepalive = (rold, rcape, rnews, rislands, rislands_new)
    return fixedargs, keepalive


def _score_seed_list_c(
    cfg: MapConfig, seeds: list[int], no_rivers_old: bool, no_rivers_new: bool
) -> list[tuple[int, float]]:
    fixedargs, _keep = _build_c_context(cfg, no_rivers_old, no_rivers_new)
    score_buf = np.zeros(1, dtype=np.float32)
    out: list[tuple[int, float]] = []
    with DLL_LOCK:
        for s in seeds:
            res = _dll.find(int(s), int(s) + 1, 1, score_buf.ctypes.data, -1e30, *fixedargs)
            if res != -1:
                out.append((int(res), float(score_buf[0])))
    return out


def _live_c_scan(
    cfg: MapConfig,
    no_rivers_old: bool,
    no_rivers_new: bool,
    target_count: int,
    randomize_start: bool,
    rng: random.Random,
) -> list[tuple[int, float]]:
    """Scan up to ~4,000,000 seeds in C (~0.25-0.4s) to gather matching seeds."""
    fixedargs, _keep = _build_c_context(cfg, no_rivers_old, no_rivers_new)
    score_buf = np.zeros(1, dtype=np.float32)
    found: list[tuple[int, float]] = []

    max_seed = 0x7FFFFFFF
    window = 3_500_000
    start = rng.randint(0, max_seed - window - 1) if randomize_start else 0
    end = min(max_seed, start + window)

    with DLL_LOCK:
        cur = start
        while cur < end and len(found) < target_count:
            res = _dll.find(cur, end, 1, score_buf.ctypes.data, -1e30, *fixedargs)
            if res == -1:
                break
            found.append((int(res), float(score_buf[0])))
            cur = int(res) + 1

    return found
