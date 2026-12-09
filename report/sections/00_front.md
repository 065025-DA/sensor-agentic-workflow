---
title: "An Agentic, KNIME-Driven Workflow for State-Aware Unbalance Detection in Rotating-Shaft Vibration Data"
---

**Group members:** Divisha [PENDING: roll number — Divisha] · Archit Mathur [PENDING: roll number — Archit] · Sana Anand [PENDING: roll number — Sana]

**Course / Faculty / Date:** Agentic AI / Sensor Data, FORE School of Management [PENDING: course code and faculty name — Sana] · 8 December 2026

**GitHub repository:** https://github.com/065025-DA/sensor-agentic-workflow

# 1. Introduction

Rotating machines fail when their shafts become unbalanced, and vibration monitoring is the standard way to detect
this early. A single vibration signal can, however, look different simply because a machine runs faster: a healthy
shaft at 1,900 RPM vibrates more than a healthy shaft at 1,100 RPM. A monitoring system that compares every moment
with one overall average therefore raises false alarms whenever the speed rises.

The project developed an agentic workflow that examined multi-thread vibration data, selected an analysis strategy
per sensor thread (z-score or Fast Fourier Transform), separated operating states from genuine faults, decided on
a maintenance action and carried it out automatically. KNIME Analytics Platform served as the data-processing and
model-development engine, five crewAI agents examined KNIME's outputs and steered it, a Jev-style decision model
made the typed decisions with probabilities, and n8n automated the whole run and routed the result.

# 2. Objectives

The brief asked for an agentic workflow, using KNIME as the data-processing and model-development engine, that:

1. took sensor data as input,
2. examined it,
3. decided how to analyse and model it ("is the z-score good enough or is an FFT needed?"),
4. guided the data-modelling engine to that strategy,
5. developed the model and analysed the data,
6. decided on suitable actions, and
7. acted.

In addition, the project had to treat different sensor threads separately, recognise that different device states
are not anomalies, use crewAI for the agents and n8n for automation, save every agent's output as a Markdown file in a
date-and-time-stamped folder, keep the code explainable, simple, modular and commented (with the FFT explained
line by line), examine whether Jev models could be used, and be built with the Superpowers skills.
