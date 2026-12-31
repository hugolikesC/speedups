# Cleaning patrols between shop aisles

A robot sweeps successive aisles in opposite directions, turning around the ends of display racks. A cross aisle leads back to the first entrance. Each shop zone has its own patrol. One-time spill jobs near displays share a return waypoint that leads onto the patrol.

Each state names the next cleaning command. Its duration includes travel to the following waypoint. Floor pace varies by aisle, and turns and spot cleaning add time. The schedule allows ten seconds per command. The result gives the next waypoint and the accumulated difference from plan in milliseconds. Negative values mean the robot is ahead.

Queries resume at aisle entrances, spill jobs or intermediate checkpoints. Changing the horizon preserves the starts and physical routes. The model assumes fixed travel times and uninterrupted service. It omits shoppers, charging breaks and new spills during a patrol.
