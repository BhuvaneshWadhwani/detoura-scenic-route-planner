# GDAL base image: includes gdal_viewshed and the other GDAL command-line tools
FROM ghcr.io/osgeo/gdal:ubuntu-small-3.10.0
RUN apt-get update && apt-get install -y --no-install-recommends python3-pip && apt-get clean
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --break-system-packages -r requirements.txt
COPY . .
CMD ["python3", "run.py"]
