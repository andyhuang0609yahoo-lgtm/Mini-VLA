import json
from scene_generator import generate_scene
import sys
from benchmark_io import new_trial_id, log_trial, log_action
case = json.loads(sys.argv[1])

method = case["method"]
if method not in ("rule", "gemini"):
    raise SystemExit("Invalid mode")
if method == "gemini":
    from gemini_parser import parse_gemini, MODEL

seed = case["seed"]
scene_positions = generate_scene(seed)
print("Initial scene:", scene_positions)

import re
import pybullet as p
import pybullet_data
import time

# 1. Initialize simulation
p.connect(p.DIRECT)
p.setAdditionalSearchPath(pybullet_data.getDataPath())
p.setGravity(0, 0, -9.81)
p.setTimeStep(1 / 240)

# Hide unnecessary GUI panels


# 2. Load ground
p.loadURDF("plane.urdf")

# 3. Create a box
def create_box(position, half_extents, color, mass):
    collision = p.createCollisionShape(
        p.GEOM_BOX,
        halfExtents=half_extents
    )

    visual = p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=half_extents,
        rgbaColor=color
    )

    body_id = p.createMultiBody(
        baseMass=mass,
        baseCollisionShapeIndex=collision,
        baseVisualShapeIndex=visual,
        basePosition=position
    )

    return body_id

# 4. Create workspace platform
table_id = create_box(
    position=[0.3, 0, 0.05],
    half_extents=[0.6, 0.45, 0.05],
    color=[0.7, 0.6, 0.5, 1],
    mass=0
)

# 5. Load Franka Panda
robot_id = p.loadURDF(
    "franka_panda/panda.urdf",
    basePosition=[0, 0, 0.1],
    useFixedBase=True
)

# Set initial joint positions
home_joints = [0, -0.5, 0, -2.2, 0, 1.8, 0.8]

for i, angle in enumerate(home_joints):
    p.resetJointState(robot_id, i, angle)
    p.setJointMotorControl2(
        robot_id, i,
        p.POSITION_CONTROL,
        targetPosition=angle
    )

# Open gripper
for i in [9, 10]:
    p.resetJointState(robot_id, i, 0.04)
    p.setJointMotorControl2(
        robot_id, i,
        p.POSITION_CONTROL,
        targetPosition=0.04
    )

# 6. Create colored blocks
red_id = create_box(
    scene_positions["red"],
    [0.025, 0.025, 0.025],
    [1, 0, 0, 1],
    0.05
)

blue_id = create_box(
    scene_positions["blue"],
    [0.025, 0.025, 0.025],
    [0, 0, 1, 1],
    0.05
)

green_id = create_box(
    scene_positions["green"],
    [0.025, 0.025, 0.025],
    [0, 1, 0, 1],
    0.05
)

# 7. Create destination zones
# Create colored destination zones

def create_zone(position, color):

    visual = p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[0.065, 0.065, 0.001],
        rgbaColor=color
    )

    return p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=visual,
        basePosition=position
    )


red_zone = create_zone(
    [0.65, 0.22, 0.101],
    [1, 0, 0, 1]
)

blue_zone = create_zone(
    [0.65, 0, 0.101],
    [0, 0, 1, 1]
)

green_zone = create_zone(
    [0.65, -0.22, 0.101],
    [0, 1, 0, 1]
)
# 8. Set camera
p.resetDebugVisualizerCamera(
    cameraDistance=1.3,
    cameraYaw=90,
    cameraPitch=-45,
    cameraTargetPosition=[0.35, 0, 0.3]
)

# 9. Import vision libraries
import numpy as np
import cv2

# 10. Camera settings
width = 640
height = 480

camera_position = [0.45, 0, 1.2]
camera_target = [0.45, 0, 0.1]
camera_up = [1, 0, 0]

# 11. View matrix
view_matrix = p.computeViewMatrix(
    cameraEyePosition=camera_position,
    cameraTargetPosition=camera_target,
    cameraUpVector=camera_up
)

# 12. Projection matrix
projection_matrix = p.computeProjectionMatrixFOV(
    fov=60,
    aspect=width / height,
    nearVal=0.01,
    farVal=3.0
)

# Move robot to observation pose
import math

observation_position = [0.15, 0, 0.45]

observation_orientation = p.getQuaternionFromEuler(
    [math.pi, 0, 0]
)

for _ in range(720):

    joint_angles = p.calculateInverseKinematics(
        robot_id,
        11,
        observation_position,
        observation_orientation,
        maxNumIterations=100,
        residualThreshold=0.0001
    )

    for i in range(7):
        p.setJointMotorControl2(
            robot_id,
            i,
            p.POSITION_CONTROL,
            targetPosition=joint_angles[i],
            force=87,
            maxVelocity=1.0
        )

    p.stepSimulation()
    pass

# 13. Let objects settle
for _ in range(240):
    p.stepSimulation()
    pass

# Save observation joint positions

observation_joints = [
    p.getJointState(robot_id, i)[0]
    for i in range(7)
]
def perceive_scene():
# 14. Capture camera image
    camera_data = p.getCameraImage(
        width=width,
        height=height,
        viewMatrix=view_matrix,
        projectionMatrix=projection_matrix,
        renderer=p.ER_TINY_RENDERER
    )

    # 15. Convert image format
    rgba_image = np.array(
        camera_data[2], dtype=np.uint8
    ).reshape(height, width, 4)

    bgr_image = cv2.cvtColor(
        rgba_image,
        cv2.COLOR_RGBA2BGR
    )
    # 15.1 Get depth buffer

    depth_buffer = np.array(
        camera_data[3],
        dtype=np.float32
    ).reshape(height, width)

    # Camera clipping planes
    near = 0.01
    far = 3.0

    # Convert depth buffer to metric depth

    depth_meters = (
        far * near /
        (far - (far - near) * depth_buffer)
    )

    # Convert camera depth to world height

    height_map = camera_position[2] - depth_meters

    print("Depth shape:", depth_meters.shape)
    print("RGB range:", int(bgr_image.min()), int(bgr_image.max()))
    print("Height range (m):", float(height_map.min()), float(height_map.max()))

    # 15.2 Create height masks

    block_height_mask = cv2.inRange(
        height_map,
        0.135,
        0.165
    )

    zone_height_mask = cv2.inRange(
        height_map,
        0.095,
        0.110
    )

    # 16. Convert BGR to HSV
    hsv_image = cv2.cvtColor(
        bgr_image, cv2.COLOR_BGR2HSV
    )

    # 17. Create color masks
    red_mask1 = cv2.inRange(
        hsv_image,
        np.array([0, 100, 80]),
        np.array([10, 255, 255])
    )

    red_mask2 = cv2.inRange(
        hsv_image,
        np.array([170, 100, 80]),
        np.array([179, 255, 255])
    )

    red_mask = cv2.bitwise_or(red_mask1, red_mask2)

    green_mask = cv2.inRange(
        hsv_image,
        np.array([40, 100, 80]),
        np.array([80, 255, 255])
    )

    blue_mask = cv2.inRange(
        hsv_image,
        np.array([100, 100, 80]),
        np.array([140, 255, 255])
    )

    # 18. Store color masks

    masks = {
        "red": red_mask,
        "green": green_mask,
        "blue": blue_mask
    }

    detected_objects = {}
    detected_zones = {}

    result_image = bgr_image.copy()


    # 19. RGB-D object detection

    for color, color_mask in masks.items():

        # Combine color and height information

        block_mask = cv2.bitwise_and(
            color_mask,
            block_height_mask
        )

        zone_mask = cv2.bitwise_and(
            color_mask,
            zone_height_mask
        )

        candidates = [
            ("block", block_mask, detected_objects),
            ("zone", zone_mask, detected_zones)
        ]

        for object_type, mask, storage in candidates:

            contours, _ = cv2.findContours(
                mask,
                cv2.RETR_EXTERNAL,
                cv2.CHAIN_APPROX_SIMPLE
            )

            if not contours:
                print(color, object_type, "not detected")
                continue

            contour = max(
                contours,
                key=cv2.contourArea
            )

            area = cv2.contourArea(contour)

            if object_type == "block" and area < 50:
                continue

            if object_type == "zone" and area < 1000:
                continue

            x, y, w, h = cv2.boundingRect(contour)

            M = cv2.moments(contour)

            if M["m00"] == 0:
                continue

            if object_type == "zone":

                # Estimate zone center from bounding box
                u = x + (w - 1) / 2
                v = y + (h - 1) / 2

                box_color = (255, 255, 255)

            else:

                # Calculate block centroid
                u = M["m10"] / M["m00"]
                v = M["m01"] / M["m00"]

                box_color = (0, 255, 255)

            storage[color] = (u, v)

            label = f"{color} {object_type}"

            cv2.rectangle(
                result_image,
                (x, y),
                (x + w, y + h),
                box_color,
                2
            )

            cv2.circle(
                result_image,
                (int(u), int(v)),
                3,
                (255, 255, 255),
                -1
            )

            cv2.putText(
                result_image,
                label,
                (x, y - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                box_color,
                1
            )

            print(
                f"{label}: "
                f"pixel=({u:.2f}, {v:.2f}), "
                f"area={area:.1f}"
            )


    print("\nDetected blocks:", detected_objects)
    print("Detected zones:", detected_zones)
    # 19.1 Prepare transformation matrices

    view = np.array(view_matrix).reshape(
        (4, 4), order="F"
    )

    projection = np.array(projection_matrix).reshape(
        (4, 4), order="F"
    )

    inverse_pv = np.linalg.inv(projection @ view)


    # 19.2 Pixel to world transformation

    def pixel_to_world(u, v, plane_z=0.15):

        # Convert pixel coordinates to NDC
        x_ndc = 2 * (u + 0.5) / width - 1
        y_ndc = 1 - 2 * (v + 0.5) / height

        # Near and far points in clip space
        near_point = np.array([
            x_ndc, y_ndc, -1, 1
        ])

        far_point = np.array([
            x_ndc, y_ndc, 1, 1
        ])

        # Transform to world coordinates
        near_world = inverse_pv @ near_point
        far_world = inverse_pv @ far_point

        # Homogeneous coordinate normalization
        near_world /= near_world[3]
        far_world /= far_world[3]

        # Calculate ray direction
        ray = far_world[:3] - near_world[:3]

        # Calculate ray-plane intersection
        if abs(ray[2]) < 1e-8:
            raise ValueError("Ray is parallel to plane")

        t = (plane_z - near_world[2]) / ray[2]

        world_point = near_world[:3] + t * ray

        return [
            float(world_point[0]),
            float(world_point[1]),
            float(plane_z)
        ]


    # 19.3 Convert blocks and zones

    world_objects = {}
    world_zones = {}

    print("\n--- Block World Coordinates ---")

    for color, (u, v) in detected_objects.items():

        position = pixel_to_world(
            u, v, plane_z=0.15
        )

        # Convert top surface to block center
        position[2] -= 0.025

        world_objects[color] = position

        print(color, np.round(position, 4))


    print("\n--- Zone World Coordinates ---")

    for color, (u, v) in detected_zones.items():

        position = pixel_to_world(
            u, v, plane_z=0.102
        )

        world_zones[color] = position

        print(color, np.round(position, 4))

    return world_objects, world_zones, result_image

# Initial perception

world_objects, world_zones, result_image = perceive_scene()

# Save original block positions

initial_positions = {
    color: position.copy()
    for color, position in world_objects.items()
}

print("\n--- Initial Position Memory ---")

for color, position in initial_positions.items():
    print(color, np.round(position, 4))

# 19.4 Evaluate localization accuracy

object_ids = {
    "red": red_id,
    "blue": blue_id,
    "green": green_id
}

print("\n--- Localization Evaluation ---")

for color, estimated_pos in world_objects.items():

    actual_pos, _ = p.getBasePositionAndOrientation(
        object_ids[color]
    )

    error = np.linalg.norm(
        np.array(estimated_pos) -
        np.array(actual_pos)
    )

    print(f"{color}:")
    print("  Estimated:", np.round(estimated_pos, 4))
    print("  Actual:   ", np.round(actual_pos, 4))
    print(f"  Error: {error * 1000:.2f} mm")

# 20. Robot control functions

end_effector_index = 11

target_orientation = p.getQuaternionFromEuler(
    [math.pi, 0, 0]
)

# Set friction
for block_id in [red_id, blue_id, green_id]:
    p.changeDynamics(
        block_id, -1,
        lateralFriction=1.0
    )

for i in [9, 10]:
    p.changeDynamics(
        robot_id, i,
        lateralFriction=1.0
    )


def step_simulation(steps):

    for _ in range(steps):
        p.stepSimulation()
        pass


def move_to(position, steps=480):

    for _ in range(steps):

        joint_angles = p.calculateInverseKinematics(
            robot_id,
            end_effector_index,
            position,
            target_orientation,
            maxNumIterations=100,
            residualThreshold=0.0001
        )

        for i in range(7):

            p.setJointMotorControl2(
                robot_id,
                i,
                p.POSITION_CONTROL,
                targetPosition=joint_angles[i],
                force=87,
                maxVelocity=1.0
            )

        p.stepSimulation()
        pass


def control_gripper(width, steps=240):

    for i in [9, 10]:

        p.setJointMotorControl2(
            robot_id,
            i,
            p.POSITION_CONTROL,
            targetPosition=width,
            force=30
        )

    step_simulation(steps)

def return_to_observation_pose():

    for i in range(7):

        p.setJointMotorControl2(
            robot_id,
            i,
            p.POSITION_CONTROL,
            targetPosition=observation_joints[i],
            force=87,
            maxVelocity=1.0
        )

    step_simulation(720)
# 21. Destination zones from vision

zones = {
    color: position[:2]
    for color, position in world_zones.items()
}


# 22. Vision-based pick and place

def pick_and_place(color, destination):
    global action_failure, placement_mm, skipped
    action_failure = "none"
    placement_mm = None
    skipped = False

    if color not in world_objects:
        action_failure = "perception"
        print("Target object not detected!")
        return False

    x, y, z = world_objects[color]

    if destination == "original":

        if color not in initial_positions:
            action_failure = "missing_memory"
            print("Original position not found!")
            return False

        target_x, target_y = initial_positions[color][:2]

    elif destination in zones:

        target_x, target_y = zones[destination]

    else:

        action_failure = "invalid_destination"
        print("Invalid destination!")
        return False

    # Avoid moving to an occupied destination

    for other_color, position in world_objects.items():

        if other_color == color:
            continue

        distance = math.hypot(
            position[0] - target_x,
            position[1] - target_y
        )

        if distance < 0.08:
            action_failure = "occupied_destination"
            print("Destination occupied by", other_color)
            return False

    # Skip unnecessary movement

    if math.hypot(x - target_x, y - target_y) < 0.015:
        actual, _ = p.getBasePositionAndOrientation(object_ids[color])
        placement_mm = 1000 * math.hypot(actual[0]-target_x, actual[1]-target_y)
        skipped = True
        print("Block is already at the destination.")
        return True
    
    safe_height = 0.40
    place_height = 0.125

    print("\n--- Executing Task ---")
    print("Target object:", color)
    print("Destination:", destination)
    print("Vision position:", [x, y, z])

    print("Step 1: Open gripper")
    control_gripper(0.04)

    print("Step 2: Approach")
    move_to([x, y, safe_height])

    print("Step 3: Descend")
    move_to([x, y, z], steps=720)

    print("Step 4: Grasp")
    control_gripper(0.0)

    print("Step 5: Lift")
    move_to([x, y, safe_height], steps=720)

    # Evaluate grasp
    lifted_pos, _ = p.getBasePositionAndOrientation(
        object_ids[color]
    )

    lift_height = lifted_pos[2] - z

    print(f"Lift height: {lift_height:.3f} m")

    if lift_height <= 0.10:
        action_failure = "grasp_failure"
        print("Grasp FAILED!")
        control_gripper(0.04)
        return False

    print("Grasp SUCCESS!")

    print("Step 6: Transport")
    move_to(
        [target_x, target_y, safe_height],
        steps=720
    )

    print("Step 7: Descend")
    move_to(
        [target_x, target_y, place_height],
        steps=720
    )
    ee_state = p.getLinkState(
        robot_id,
        end_effector_index,
        computeForwardKinematics=True
    )

    ee_position = np.array(ee_state[4])

    desired_position = np.array([
        target_x,
        target_y,
        place_height
    ])

    block_position, _ = (
        p.getBasePositionAndOrientation(
            object_ids[color]
        )
    )

    print("\n--- Placement Diagnostics ---")

    print("Desired EE:", desired_position)
    print("Actual EE:", ee_position)

    print(
        "IK error (mm):",
        np.linalg.norm(
            ee_position - desired_position
        ) * 1000
    )

    print("Block before release:", block_position)

    print(
        "Block XY error before release (mm):",
        np.linalg.norm(
            np.array(block_position[:2])
            - desired_position[:2]
        ) * 1000
    )
    print("Step 8: Release")
    control_gripper(0.04)
    released_pos, _ = p.getBasePositionAndOrientation(object_ids[color])
    print("Block after opening gripper:", released_pos)
    print("XY error after opening (mm):", 1000 * math.hypot(released_pos[0]-target_x, released_pos[1]-target_y))

    print("Step 9: Retreat")
    move_to(
        [target_x, target_y, safe_height]
    )

    step_simulation(480)

    # Evaluate placement
    final_pos, _ = p.getBasePositionAndOrientation(
        object_ids[color]
    )

    error_x = final_pos[0] - target_x
    error_y = final_pos[1] - target_y

    position_error = math.hypot(error_x, error_y)
    placement_mm = position_error * 1000

    velocity, _ = p.getBaseVelocity(
        object_ids[color]
    )

    speed = np.linalg.norm(velocity)

    inside_zone = (
        abs(error_x) <= 0.04
        and abs(error_y) <= 0.04
    )

    on_table = abs(final_pos[2] - 0.125) < 0.01

    success = (
        inside_zone
        and on_table
        and speed < 0.01
    )

    print("Final position:", final_pos)
    print(f"Placement error: {position_error * 1000:.2f} mm")

    if success:
        print("Pick and Place SUCCESS!")
    else:
        action_failure = "placement_failure"
        print("Pick and Place FAILED!")

    return success

# Language understanding module

def parse_command(command):

    command = command.lower().strip()

    colors = ["red", "green", "blue"]

    # Find color words in the command
    found_colors = re.findall(
        r"\b(?:red|green|blue)\b",
        command
    )

    # Restore all blocks
    if "original" in command and "all" in command:

        return [
            {
                "action": "restore",
                "object": color,
                "destination": "original"
            }
            for color in colors
        ]

    # Restore a single block
    if "original" in command and len(found_colors) == 1:

        return [{
            "action": "restore",
            "object": found_colors[0],
            "destination": "original"
        }]

    # Sort all blocks by color
    if "sort" in command and "all" in command:

        return [
            {
                "action": "move",
                "object": color,
                "destination": color
            }
            for color in colors
        ]

    # Move a single block
    if len(found_colors) == 2:

        return [{
            "action": "move",
            "object": found_colors[0],
            "destination": found_colors[1]
        }]

    # Unsupported command
    return []


try:
    trial_id = new_trial_id()
    command = case["command"]
    start = time.perf_counter()
    tasks = parse_gemini(command) if method == "gemini" else parse_command(command)
    elapsed = time.perf_counter()-start
    expected = case["expected"]
    correct = tasks == expected
    row = dict(trial_id=trial_id, case_id=case["case_id"], method=method,
        model=MODEL if method=="gemini" else "keyword_rules", scene_id=f"seed_{seed}",
        difficulty=case["difficulty"], command=command, expected_plan=json.dumps(expected,ensure_ascii=False),
        generated_plan=json.dumps(tasks,ensure_ascii=False), parsing_correct=int(correct),
        parsing_time_s=elapsed, planned_actions=len(tasks or []), completed_actions=0,
        task_success=0, execution_time_s=None, failure_type="none", execution_attempted=0)
    if not correct:
        row["failure_type"] = "api_or_parser_error" if tasks is None else "incorrect_plan"
    else:
        row["execution_attempted"] = 1
        execution_start = time.perf_counter()
        for index, task in enumerate(tasks,1):
            color, destination = task["object"], task["destination"]
            for attempt in (1,2):
                start = time.perf_counter()
                return_to_observation_pose()
                world_objects, world_zones, result_image = perceive_scene()
                zones = {c:pos[:2] for c,pos in world_zones.items()}
                loc = placement_mm = None
                skipped = False
                action_failure = "none"
                if color in world_objects:
                    actual,_ = p.getBasePositionAndOrientation(object_ids[color])
                    loc = float(np.linalg.norm(np.array(world_objects[color])-np.array(actual))*1000)
                if len(world_objects)!=3 or (destination!="original" and destination not in zones):
                    success=False
                    action_failure="perception"
                else:
                    success=pick_and_place(color,destination)
                    return_to_observation_pose()
                log_action(dict(trial_id=trial_id,action_index=index,attempt=attempt,object=color,destination=destination,
                    localization_error_mm=loc,placement_error_mm=placement_mm,execution_time_s=time.perf_counter()-start,
                    success=int(success),failure_type=action_failure,skipped=int(skipped)))
                if success or action_failure!="grasp_failure": break
            if not success:
                row["failure_type"]=action_failure
                break
            row["completed_actions"]+=1
        row["execution_time_s"]=time.perf_counter()-execution_start
        row["task_success"]=int(row["completed_actions"]==len(expected))
    log_trial(row)
    print("BENCHMARK RESULT",row["case_id"],method,row["task_success"],row["failure_type"],flush=True)
finally:
    p.disconnect()
