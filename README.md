# Convert-IFS-Hres-for-WRF-WPS
Automated ECMWF HRES FTP downloader and preprocessing pipeline for WRF/WPS. Downloads new GRIB files, organizes by initialization time, splits PL/SFC fields using ecCodes, crops Indonesia domain with CDO, prevents duplicate processing, and performs automatic retention cleanup for operational HPC workflows.
