#!/bin/bash

# =====================================================
# ACTIVATE CONDA
# =====================================================

source ~/.bashrc

conda activate wrf_env

# =====================================================
# RUN PYTHON PROCESS
# =====================================================

python /scratch/dmu/ecmwf3/watchdog_convert_ifs.py \
>> /scratch/dmu/ecmwf3/watchdog_convert.log 2>&1

# =====================================================
# CLEANUP RETENTION > 3 DAYS
# =====================================================

find /scratch/dmu/ecmwf3/ \
    -mindepth 1 \
    -maxdepth 1 \
    -type d \
    -mtime +3 \
    -exec rm -rf {} \;

# =====================================================
# CLEAN OLD LOG > 30 DAYS
# =====================================================

find /scratch/dmu/ecmwf3/ \
    -name "*.log" \
    -mtime +30 \
    -delete