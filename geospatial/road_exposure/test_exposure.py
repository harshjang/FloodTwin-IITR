"""Invented metre offsets from a fictitious UTM grid origin. No campus data."""

import math
import unittest
import warnings

from shapely.geometry import LineString, MultiLineString, MultiPolygon, Point, Polygon

from geospatial.road_exposure import measure_exposure


CRS = "EPSG:32643"


def xy(x, y):
    return 500_000 + x, 3_000_000 + y


def line(*points):
    return LineString([xy(*p) for p in points])


def rectangle(left, bottom, right, top):
    return Polygon([xy(left, bottom), xy(right, bottom),
                    xy(right, top), xy(left, top)])


BOX = rectangle(2, 2, 6, 5)
ROAD = line((0, 3), (8, 3))


def measure(road=ROAD, floods=(BOX,)):
    return measure_exposure(road, floods, road_crs=CRS, flood_crs=CRS)


class ExposureTests(unittest.TestCase):
    def check(self, result, length, percent, contact, boundary=0):
        self.assertAlmostEqual(result.exposed_m, length, delta=1e-8)
        self.assertAlmostEqual(result.percent, percent, delta=1e-8)
        self.assertAlmostEqual(result.boundary_m, boundary, delta=1e-8)
        self.assertEqual(result.contact, contact)

    def test_both_endpoints_outside(self):
        result = measure()
        self.assertEqual(result.total_m, 8)
        self.check(result, 4, 50, "interior")

    def test_inside(self):
        self.check(measure(line((3, 4), (5, 4))), 2, 100, "interior")

    def test_outside(self):
        self.check(measure(line((0, 7), (8, 7))), 0, 0, "none")

    def test_corner_and_tangent(self):
        for end in [(2, 2), (4, 0)]:
            self.check(measure(line((0, 4), end)), 0, 0, "point")
        self.check(measure(line((0, 1), (2, 2))), 0, 0, "point")

    def test_boundary_run(self):
        self.check(measure(line((8, 2), (0, 2))), 0, 0, "boundary", 4)

    def test_boundary_then_interior(self):
        self.check(measure(line((2, 2), (4, 2), (4, 4))), 2, 50, "interior", 2)

    def test_diagonal_reversed(self):
        self.check(measure(line((8, 8), (0, 0))), 3 * math.sqrt(2), 37.5, "interior")

    def test_overlapping_and_duplicate_polygons(self):
        # [2, 6] union [4, 8] covers six of eight metres.
        other = rectangle(4, 2, 8, 5)
        self.check(measure(ROAD, [BOX, other, BOX]), 6, 75, "interior")

    def test_shared_edge_becomes_interior(self):
        other = rectangle(6, 2, 8, 5)
        self.check(measure(line((6, 2), (6, 5)), [BOX, other]), 3, 100, "interior")

    def test_multipart_weighted_length(self):
        road = MultiLineString([line((0, 3), (6, 3)), line((7, 3), (9, 3))])
        area = MultiPolygon([BOX, rectangle(7, 2, 8, 5)])
        self.check(measure(road, [area]), 5, 62.5, "interior")

    def test_hole(self):
        hole = rectangle(3, 2.5, 5, 4)
        self.check(measure(ROAD, [Polygon(BOX.exterior, [hole.exterior])]),
                   2, 25, "interior")

    def test_empty_collection(self):
        self.check(measure(ROAD, []), 0, 0, "none")

    def test_crs_contract(self):
        for bad in ("EPSG:4326", "EPSG:2263", None, "invalid"):
            with self.subTest(crs=bad), self.assertRaises(ValueError):
                measure_exposure(ROAD, [BOX], road_crs=CRS, flood_crs=bad)

    def test_mismatched_projected_metre_crss(self):
        # Both use metres, but UTM zones 43N and 44N have different origins.
        with self.assertRaisesRegex(ValueError, "CRS must match"):
            measure_exposure(ROAD, [BOX], road_crs="EPSG:32643", flood_crs="EPSG:32644")

    def test_repeated_multiline_component(self):
        with self.assertRaisesRegex(ValueError, "Road must be simple"):
            measure(MultiLineString([ROAD, ROAD]))

    def test_partially_overlapping_multiline_components(self):
        # Offsets 4 through 6 would otherwise contribute twice to the denominator.
        road = MultiLineString([line((0, 3), (6, 3)), line((4, 3), (8, 3))])
        with self.assertRaisesRegex(ValueError, "Road must be simple"):
            measure(road)

    def test_invalid_roads(self):
        for road in [None, Point(0, 0), LineString(), line((1, 1), (1, 1)),
                     line((0, 0), (4, 0), (1, 0)), line((1, 2), (math.inf, 2)),
                     LineString([(0, 0, 1), (1, 1, 2)])]:
            with self.subTest(road=road), self.assertRaises(ValueError):
                measure(road)

    def test_invalid_polygons(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            nonfinite = Polygon([(0, 0), (math.nan, 2), (1, 0)])
        for invalid in [None, Polygon(), ROAD, nonfinite,
                        Polygon([(0, 0), (1, 1), (2, 2)]),
                        Polygon([(0, 0), (2, 2), (2, 0), (0, 2)])]:
            with self.subTest(shape=invalid), self.assertRaises(ValueError):
                measure(ROAD, [BOX, invalid])
