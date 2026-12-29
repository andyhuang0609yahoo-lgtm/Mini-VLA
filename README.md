# Mini-VLA
LLM-based robotic manipulation with RGB-D perception and PyBullet simulation.

# Mini-VLA: LLM-Based Robotic Manipulation System

## Overview

Mini-VLA is a modular robotic manipulation system inspired by
Vision-Language-Action (VLA) models.

This project integrates RGB-D perception, natural language task
planning, and conventional robotic motion control in a PyBullet
simulation environment.

The objective is to compare rule-based parsing and LLM-based
parsing under different levels of natural language complexity.

## System Architecture

- Vision: RGB-D perception and HSV color segmentation
- Language: Rule-based parsing and Gemini 3.5 Flash-Lite
- Action: Inverse kinematics and joint position control
- Evaluation: Automated benchmarking and statistical analysis

## Simulation Environment

- Robot: 7-DOF Franka Panda
- Simulator: PyBullet
- Objects: Red, green, and blue blocks
- Tasks: Pick-and-place manipulation
- Camera resolution: 640 x 480
- Randomized object positions

## Experimental Design

A total of 120 trials (60 paired test cases) were conducted
using three levels of command complexity:

- Level 1: Standard English commands
- Level 2: Paraphrased and multilingual commands
- Level 3: Complex and multi-step commands

Both methods share the same perception and motion control modules.

## Experimental Results

| Metric | Rule-based | Gemini |
|---|---:|---:|
| Overall Parsing Accuracy | 50.00% | 86.67% |
| Level 1 Parsing Accuracy | 100% | 80% |
| Level 2 Parsing Accuracy | 50% | 85% |
| Level 3 Parsing Accuracy | 0% | 95% |
| Task Success Rate | 48.33% | 80.00% |
| Mean Parsing Latency | 0.131 ms | 1.784 s |
| Mean Localization Error | 1.882 mm | 1.851 mm |
| Mean Placement Error | 17.036 mm | 16.622 mm |

### Command Parsing Accuracy

![Parsing Accuracy](analysis/01_parsing_accuracy.png)

### Task Success Rate

![Task Success](analysis/02_task_success.png)

### Parsing Latency

![Parsing Latency](analysis/03_latency.png)

Gemini demonstrated greater flexibility in processing complex
natural language commands, while rule-based parsing provided
significantly lower latency.

Task execution in the benchmark was gated by reference-plan
validation.

## Installation

Python 3.11 is recommended.

```bash
conda create -n mini-vla python=3.11
conda activate mini-vla
conda install -c conda-forge pybullet
pip install opencv-python numpy google-genai pydantic pandas matplotlib scipy
```

## Usage

### Rule-based manipulation

```bash
python rule_based_vla.py
```

### Gemini-based manipulation

Set your own Gemini API key before running the program.

Windows Command Prompt:

```cmd
set "GEMINI_API_KEY=YOUR_API_KEY"
python gemini_vla.py
```

Example command:

Move the red block to the blue zone.

### Automated benchmark

```bash
python run_benchmark.py --mode smoke
python run_benchmark.py --mode full
```

### Data analysis

```bash
python analyze_results.py 
```

## Limitations

- Simulation-only evaluation
- Limited object categories
- HSV-based object detection
- External API latency and availability
- Predefined motion control procedures
- Reference-plan and simulator ground-truth validation

This project is a modular VLA-inspired system rather than
an end-to-end trained VLA model.

## Future Work

- Deep learning-based object detection
- Advanced motion planning and closed-loop control
- Hybrid rule-based and LLM-based task planning
- Integration with end-to-end VLA models
- Sim-to-real deployment using ROS 2 and MoveIt 2

## References

1. Ichter et al., Do As I Can, Not As I Say:
   Grounding Language in Robotic Affordances, 2023.
   https://proceedings.mlr.press/v205/ichter23a.html

2. Brohan et al., RT-2: Vision-Language-Action Models
   Transfer Web Knowledge to Robotic Control, 2023.
   https://arxiv.org/abs/2307.15818

## Academic Project

Department of Mechanical Engineering

National Taiwan University of Science and Technology (NTUST)

December 2026
