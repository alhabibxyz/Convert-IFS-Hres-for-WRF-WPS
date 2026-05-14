# -*- coding: utf-8 -*-

import os
import re
import subprocess
from ftplib import FTP

# =====================================================
# FTP CONFIG
# =====================================================

FTP_HOST = "10.20.229.17"      # ganti IP / hostname FTP
FTP_USER = "bmkg"    # ganti username
FTP_PASS = "bmkg@2025"    # ganti password

# =====================================================
# BASE DIRECTORY
# =====================================================

BASE_OUTDIR = "/scratch/dmu/ecmwf3"

os.makedirs(BASE_OUTDIR, exist_ok=True)

# =====================================================
# LOG FILE
# =====================================================

log_file = os.path.join(
    BASE_OUTDIR,
    "processed_files.log"
)

processed_files = set()

if os.path.exists(log_file):
    with open(log_file, "r") as f:
        processed_files = set(
            line.strip() for line in f
        )

# =====================================================
# LOCK FILE
# =====================================================

lock_file = "/tmp/watchdog_convert_ifs.lock"

if os.path.exists(lock_file):
    print("Another process still running.")
    exit()

open(lock_file, "w").close()

# =====================================================
# DOMAIN INDONESIA
# =====================================================

lon_min = 89.5
lon_max = 145.5
lat_min = -15.5
lat_max = 15.5

# =====================================================
# EXECUTABLE
# =====================================================

grib_copy_exe = os.path.expanduser(
    "~/.conda/envs/wrf_env/bin/grib_copy"
)

cdo_exe = os.path.expanduser(
    "~/.conda/envs/wrf_env/bin/cdo"
)

try:

    # =================================================
    # CONNECT FTP
    # =================================================

    print("Connecting FTP...")

    ftp = FTP(FTP_HOST)
    ftp.login(
        user=FTP_USER,
        passwd=FTP_PASS
    )

    # =================================================
    # LIST FILES
    # =================================================

    ftp_files = ftp.nlst()

    print(f"Total FTP files: {len(ftp_files)}")

    # =================================================
    # LOOP FILES
    # =================================================

    for ftp_filename in ftp_files:

        # =============================================
        # FILTER ECMWF HRES A1D
        # =============================================

        if not ftp_filename.startswith(
            "T_ZECM00_C_ECMW"
        ):
            continue

        if "_A1D" not in ftp_filename:
            continue

        if not ftp_filename.endswith(".grib"):
            continue

        # =============================================
        # SKIP IF ALREADY PROCESSED
        # =============================================

        if ftp_filename in processed_files:
            print(f"SKIP: {ftp_filename}")
            continue

        print("\n===================================")
        print("PROCESSING:")
        print(ftp_filename)

        # =============================================
        # EXTRACT TIME
        # =============================================

        match = re.search(
            r'R(\d{14})_(\d{14})',
            ftp_filename
        )

        if not match:
            print("Cannot parse time info")
            continue

        init_full = match.group(1)
        valid_full = match.group(2)

        init_folder = init_full[:10]
        valid_time = valid_full

        # =============================================
        # DIRECTORY
        # =============================================

        init_dir = os.path.join(
            BASE_OUTDIR,
            init_folder
        )

        converted_dir = os.path.join(
            init_dir,
            "converted"
        )

        os.makedirs(init_dir, exist_ok=True)
        os.makedirs(converted_dir, exist_ok=True)

        # =============================================
        # ORIGINAL FILE
        # =============================================

        local_grib = os.path.join(
            init_dir,
            f"ecmwf_A1_{valid_time}.grib"
        )

        # =============================================
        # DOWNLOAD FILE
        # =============================================

        print("Downloading file...")

        with open(local_grib, "wb") as f:
            ftp.retrbinary(
                f"RETR {ftp_filename}",
                f.write
            )

        print("Downloaded:")
        print(local_grib)

        # =============================================
        # TEMP FILE
        # =============================================

        tmp_pl = os.path.join(
            converted_dir,
            f"tmp_{valid_time}.pl.grib"
        )

        tmp_sfc = os.path.join(
            converted_dir,
            f"tmp_{valid_time}.sfc.grib"
        )

        # =============================================
        # FINAL FILE
        # =============================================

        final_pl = os.path.join(
            converted_dir,
            f"ecmwf_A1_{valid_time}_pl.grib"
        )

        final_sfc = os.path.join(
            converted_dir,
            f"ecmwf_A1_{valid_time}_sfc.grib"
        )

        # =============================================
        # SPLIT PL
        # =============================================

        cmd_pl = [
            grib_copy_exe,
            "-w",
            "editionNumber=1,typeOfLevel=isobaricInhPa",
            local_grib,
            tmp_pl
        ]

        print("Creating PL...")

        subprocess.run(
            cmd_pl,
            check=True
        )

        if not os.path.exists(tmp_pl):
            print("PL file not created")
            continue

        # =============================================
        # SPLIT SFC
        # =============================================

        cmd_sfc = [
            grib_copy_exe,
            "-w",
            "editionNumber=1,typeOfLevel=surface/depthBelowLandLayer/meanSea/heightAboveGround",
            local_grib,
            tmp_sfc
        ]

        print("Creating SFC...")

        subprocess.run(
            cmd_sfc,
            check=True
        )

        if not os.path.exists(tmp_sfc):
            print("SFC file not created")
            continue

        # =============================================
        # CROP PL
        # =============================================

        cmd_crop_pl = [
            cdo_exe,
            f"sellonlatbox,{lon_min},{lon_max},{lat_min},{lat_max}",
            tmp_pl,
            final_pl
        ]

        print("Cropping PL Indonesia domain...")

        subprocess.run(
            cmd_crop_pl,
            check=True
        )

        if os.path.exists(tmp_pl):
            os.remove(tmp_pl)

        # =============================================
        # CROP SFC
        # =============================================

        cmd_crop_sfc = [
            cdo_exe,
            f"sellonlatbox,{lon_min},{lon_max},{lat_min},{lat_max}",
            tmp_sfc,
            final_sfc
        ]

        print("Cropping SFC Indonesia domain...")

        subprocess.run(
            cmd_crop_sfc,
            check=True
        )

        if os.path.exists(tmp_sfc):
            os.remove(tmp_sfc)

        # =============================================
        # SAVE LOG
        # =============================================

        with open(log_file, "a") as f:
            f.write(ftp_filename + "\n")

        print("DONE:")
        print(final_pl)
        print(final_sfc)

    ftp.quit()

finally:

    if os.path.exists(lock_file):
        os.remove(lock_file)

print("\n===================================")
print("ALL FILES COMPLETED")
print("===================================")