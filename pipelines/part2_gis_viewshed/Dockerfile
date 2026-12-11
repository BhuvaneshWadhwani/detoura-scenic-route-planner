FROM python:3.12-slim
# GDAL command-line tools (gdalinfo, gdalwarp, gdal_viewshed).
# rasterio / geopandas bring their own GDAL via pip wheels.
RUN apt-get update && apt-get install -y --no-install-recommends gdal-bin && apt-get clean
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "run.py"]
