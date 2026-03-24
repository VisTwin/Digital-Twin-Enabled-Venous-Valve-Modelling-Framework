# Web-based interface for Venous Valve Modelling

A web-based parametric framework for generating venous valve geometries, performing 2D mesh generation, and enabling 3D visualization and STL export. The tool is designed to support geometry creation for computational fluid dynamics (CFD), fluid–structure interaction (FSI), and microfluidic lab-on-chip studies.

## Overview

This repository contains a Python/Flask-based application for constructing idealized venous valve geometries from a set of physiologically interpretable input parameters. The framework allows users to:

- generate 2D venous valve geometries interactively
- visualize an extruded 3D lab-on-chip style geometry
- create a 2D triangular mesh inside the valve domain
- export STL geometry for downstream simulation or fabrication
- adjust geometric parameters directly through a browser interface

The present version focuses on **geometry generation and mesh construction**. It does **not** perform CFD or FSI simulations directly, but the generated geometries and meshes can be exported for use in downstream numerical workflows.

## Features

- **Parametric valve geometry generation**
  - vein radius
  - sinus maximum radius
  - sinus length
  - leaflet spacing
  - leaflet thickness
  - leaflet extension
  - fillet radius
  - top and bottom axial extension
  - extrusion thickness

- **2D visualization**
  - renders the valve geometry in the browser

- **3D visualization**
  - extrudes the 2D geometry into a lab-on-chip style 3D geometry
  - supports interactive rotation and zoom through Plotly

- **2D mesh generation**
  - hexagonal interior point distribution
  - Delaunay triangulation
  - masking of triangles outside the physical domain

- **STL export**
  - exports the extruded geometry as an ASCII STL file
