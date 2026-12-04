"""Geographic algorithms and optional constrained route solver."""
from collections import deque
from math import cos, hypot, radians

from .geo import haversine_distance_km


def route_offset_km(lat, lng, stops):
    points = sorted(stops, key=lambda stop: stop.sequence)
    if len(points) < 2:
        return None
    longitude_scale = 111.195 * cos(radians(lat))
    vectors = [((stop.lng - lng) * longitude_scale, (stop.lat - lat) * 111.195)
               for stop in points]
    distances = []
    for (ax, ay), (bx, by) in zip(vectors, vectors[1:]):
        dx, dy = bx - ax, by - ay
        length = dx * dx + dy * dy
        fraction = max(0, min(1, -(ax * dx + ay * dy) / length)) if length else 0
        distances.append(hypot(ax + fraction * dx, ay + fraction * dy))
    return min(distances)


def dbscan(points, radius_km, min_points):
    def neighbors(index):
        lat, lng = points[index]
        return [i for i, (other_lat, other_lng) in enumerate(points)
                if haversine_distance_km(lat, lng, other_lat, other_lng) <= radius_km]

    labels = [None] * len(points)
    cluster = 0
    for index in range(len(points)):
        if labels[index] is not None:
            continue
        nearby = neighbors(index)
        if len(nearby) < min_points:
            labels[index] = -1
            continue
        labels[index] = cluster
        pending = deque(nearby)
        queued = set(nearby)
        while pending:
            candidate = pending.popleft()
            if labels[candidate] == -1:
                labels[candidate] = cluster
            if labels[candidate] is not None:
                continue
            labels[candidate] = cluster
            support = neighbors(candidate)
            if len(support) >= min_points:
                pending.extend(i for i in support if i not in queued)
                queued.update(support)
        cluster += 1
    return labels


def optimize_route(stops, pickup_counts, capacity):
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2

    if len(stops) < 2 or sum(pickup_counts) > capacity:
        return None
    manager = pywrapcp.RoutingIndexManager(len(stops), 1, [0], [len(stops) - 1])
    model = pywrapcp.RoutingModel(manager)
    matrix = [[round(1000 * haversine_distance_km(a.lat, a.lng, b.lat, b.lng))
               for b in stops] for a in stops]
    cost = model.RegisterTransitCallback(
        lambda a, b: matrix[manager.IndexToNode(a)][manager.IndexToNode(b)])
    model.SetArcCostEvaluatorOfAllVehicles(cost)
    demand = model.RegisterUnaryTransitCallback(lambda index: pickup_counts[manager.IndexToNode(index)])
    model.AddDimensionWithVehicleCapacity(demand, 0, [capacity], True, "Seats")
    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    params.time_limit.FromMilliseconds(250)
    solution = model.SolveWithParameters(params)
    if solution is None:
        return None
    index = model.Start(0)
    ordered = []
    while not model.IsEnd(index):
        ordered.append(stops[manager.IndexToNode(index)])
        index = solution.Value(model.NextVar(index))
    return [*ordered, stops[-1]]
