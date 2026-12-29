import random
import math


def generate_scene(seed):

    rng = random.Random(seed)

    colors = ["red", "green", "blue"]

    positions = {}

    min_distance = 0.12

    for color in colors:

        for attempt in range(1000):

            x = rng.uniform(0.35, 0.53)
            y = rng.uniform(-0.23, 0.23)
            z = 0.125

            valid = True

            for pos in positions.values():

                distance = math.hypot(
                    x - pos[0],
                    y - pos[1]
                )

                if distance < min_distance:
                    valid = False
                    break

            if valid:

                positions[color] = [x, y, z]

                break

        else:

            raise RuntimeError(
                "Unable to generate valid scene"
            )

    return positions