# Odoo 20 with the smart_school module baked in.
FROM odoo:20

# Not under /mnt/extra-addons: that path is a VOLUME in the base image, so a
# redeploy could keep serving the old copy of the module from that volume.
COPY --chown=odoo:odoo smart_school /opt/school-addons/smart_school
COPY --chmod=755 deploy/start.sh /usr/local/bin/school-start.sh

ENTRYPOINT ["/usr/local/bin/school-start.sh"]
