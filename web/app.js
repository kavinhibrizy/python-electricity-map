/* PLN Map Studio — iOS Edition
 * Mengadopsi seluruh fitur interaktif dari GI_Map_Interactive.html
 * dengan tambahan import Excel/CSV fleksibel (2 atau 3 kolom) & UI bergaya iPhone.
 */

(function () {
  "use strict";

  const STORAGE_KEY = "pln_web_topology_state_v1";
  const DEFAULT_CENTER = [-7.2, 109.5];
  const DEFAULT_ZOOM = 7;

  // Global App State
  let map = null;
  let streetTileLayer = null;
  let kabupatenLayer = null;
  let kabLabelsGroup = null;
  let kotaLabelsGroup = null;
  let giLabelsVisible = true;
  let polygonsVisible = true;

  window.allNodes = [];
  window.drawnLines = [];
  window.selectedFeatureNames = [];
  window.selectedFeatures = [];
  window.selectedStartNode = null;

  window.currentDrawMode = "connect";
  window.currentLineType = "double";
  window.currentLineColor = "red";
  let importMode = "replace"; // "replace" | "append"

  // Modal state
  let nodeModalContext = null; // { mode: 'add'|'edit', lat, lon, node, isGitet, color }
  let pendingUploadRows = null;
  let pendingUploadFilename = "";

  // Pan slider tracking
  let lastPanX = 0;
  let lastPanY = 0;
  let toastTimer = null;

  // ==================== HELPERS ====================
  function getColorHex(colorName) {
    if (colorName === "yellow") return "#FBC02D";
    if (colorName === "blue") return "#1565C0";
    if (colorName === "grey" || colorName === "abu") return "#757575";
    if (colorName === "green" || colorName === "ijo") return "#2E7D32";
    return "#D32F2F";
  }

  function getCleanName(name) {
    if (!name) return "";
    return String(name).replace(/^(GITET|GI)\s+/i, "").trim();
  }

  function getTrafoSVG(w = 4.5, h = 6) {
    return (
      '<svg width="' + w + '" height="' + h +
      '" viewBox="0 0 12 16" style="display:block;margin:auto;pointer-events:none;">' +
      '<circle cx="6" cy="4.5" r="3.8" fill="none" stroke="#000000" stroke-width="1.6"/>' +
      '<circle cx="6" cy="11.5" r="3.8" fill="none" stroke="#000000" stroke-width="1.6"/>' +
      "</svg>"
    );
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function showToast(msg) {
    const el = document.getElementById("ios-toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2600);
  }

  function updateStatusUI(subtitleMsg) {
    const sub = document.getElementById("status-banner");
    if (sub && subtitleMsg) sub.textContent = subtitleMsg;

    const sn = document.getElementById("stat-nodes");
    const sl = document.getElementById("stat-lines");
    if (sn) sn.textContent = window.allNodes.length + " Node";
    if (sl) sl.textContent = window.drawnLines.length + " Line";
  }

  // ==================== MAP INITIALIZATION ====================
  function initMap() {
    map = L.map("map", {
      center: DEFAULT_CENTER,
      zoom: DEFAULT_ZOOM,
      zoomControl: false,
      attributionControl: true,
    });

    L.control.scale({ position: "bottomright", imperial: false }).addTo(map);

    streetTileLayer = L.tileLayer(
      "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
      {
        attribution: "&copy; OpenStreetMap &copy; CARTO",
        maxZoom: 19,
      }
    );

    kabLabelsGroup = L.layerGroup();
    kotaLabelsGroup = L.layerGroup();

    // Render Kabupaten/Kota Polygons from extracted reference GeoJSON
    if (window.PLN_KABUPATEN_GEOJSON && window.PLN_KABUPATEN_GEOJSON.features) {
      kabupatenLayer = L.geoJSON(window.PLN_KABUPATEN_GEOJSON, {
        style: () => getPolygonStyle(false),
        onEachFeature: (feature, layer) => {
          const props = feature.properties || {};
          const name = props.NAME_2 || "";
          const type = props.TYPE_2 || "";
          layer.bindTooltip(`<b>${escapeHtml(name)}</b><br><span style="color:#666">${escapeHtml(type)}</span>`, {
            sticky: true,
            direction: "auto",
          });

          layer.on("mouseover", function () {
            if (!window.selectedFeatureNames.includes(name)) {
              layer.setStyle({ fillColor: "#E5E5EA", color: "#8E8E93", weight: 1.5 });
            }
          });
          layer.on("mouseout", function () {
            const isBlocked = window.selectedFeatureNames.includes(name);
            layer.setStyle(getPolygonStyle(isBlocked));
          });
          layer.on("click", function (e) {
            L.DomEvent.stopPropagation(e);
            const mode = window.currentDrawMode;
            if (mode === "add_node" || mode === "add_gitet" || mode === "add_connector") {
              handleMapAddClick(e.latlng.lat, e.latlng.lng);
              return;
            }
            if (mode === "block") {
              toggleBlockedRegion(name, feature, layer);
            }
          });

          // Build centroid labels for Kabupaten and Kota
          const center = computeFeatureCentroid(feature.geometry);
          if (center) {
            const labelHtml =
              `<div style="font-size:6pt;font-weight:700;color:#1c1c1e;text-shadow:1px 1px 2px #fff,-1px -1px 2px #fff;white-space:nowrap;text-align:center;">${escapeHtml(name)}</div>`;
            const lbl = L.marker([center[0], center[1]], {
              interactive: false,
              icon: L.divIcon({
                className: "clean-label-icon",
                html: labelHtml,
                iconSize: [110, 16],
                iconAnchor: [55, 8],
              }),
            });
            if (type === "Kabupaten") lbl.addTo(kabLabelsGroup);
            else lbl.addTo(kotaLabelsGroup);
          }
        },
      }).addTo(map);
    }

    map.on("click", function (e) {
      const mode = window.currentDrawMode;
      if (mode === "add_node" || mode === "add_gitet" || mode === "add_connector") {
        handleMapAddClick(e.latlng.lat, e.latlng.lng);
      }
    });

    map.on("zoomend", function () {
      window.drawnLines.forEach((l) => window.redrawLine(l));
    });

    restoreOrLoadDefaultData();
    setupDropzone();
  }

  function getPolygonStyle(isBlocked) {
    const isStreet = document.body.classList.contains("basemap-street");
    if (isBlocked) {
      return {
        fillColor: "#ADADAD",
        color: "#636366",
        weight: 1.8,
        fillOpacity: isStreet ? 0.58 : 0.95,
      };
    }
    return {
      fillColor: isStreet ? "#FFFFFF" : "#F5F5F7",
      color: isStreet ? "#8E8E93" : "#C7C7CC",
      weight: 1.0,
      fillOpacity: isStreet ? 0.16 : 0.9,
    };
  }

  function computeFeatureCentroid(geometry) {
    if (!geometry || !geometry.coordinates) return null;
    let ring = null;
    if (geometry.type === "Polygon") {
      ring = geometry.coordinates[0];
    } else if (geometry.type === "MultiPolygon") {
      // Pick largest polygon ring
      let maxLen = 0;
      geometry.coordinates.forEach((poly) => {
        if (poly[0] && poly[0].length > maxLen) {
          maxLen = poly[0].length;
          ring = poly[0];
        }
      });
    }
    if (!ring || ring.length === 0) return null;
    let sumLat = 0, sumLon = 0;
    ring.forEach((pt) => {
      sumLon += pt[0];
      sumLat += pt[1];
    });
    return [sumLat / ring.length, sumLon / ring.length];
  }

  function toggleBlockedRegion(name, feature, layer) {
    const idx = window.selectedFeatureNames.indexOf(name);
    if (idx > -1) {
      window.selectedFeatureNames.splice(idx, 1);
      window.selectedFeatures = window.selectedFeatures.filter(
        (f) => !(f && f.properties && f.properties.NAME_2 === name)
      );
      if (layer) layer.setStyle(getPolygonStyle(false));
    } else {
      window.selectedFeatureNames.push(name);
      if (feature && !window.selectedFeatures.some((f) => f?.properties?.NAME_2 === name)) {
        window.selectedFeatures.push(feature);
      }
      if (layer) layer.setStyle(getPolygonStyle(true));
    }
    updateBlockedChips();
    window.autoSaveState();
  }

  function refreshAllPolygonStyles() {
    if (!kabupatenLayer) return;
    kabupatenLayer.eachLayer((layer) => {
      const name = layer?.feature?.properties?.NAME_2;
      const isBlocked = window.selectedFeatureNames.includes(name);
      layer.setStyle(getPolygonStyle(isBlocked));
    });
  }

  function updateBlockedChips() {
    const list = document.getElementById("selected-list");
    if (!list) return;
    if (window.selectedFeatureNames.length === 0) {
      list.innerHTML = '<span class="empty-hint">Belum ada daerah terpilih</span>';
      return;
    }
    list.innerHTML = window.selectedFeatureNames
      .map(
        (name) =>
          `<span class="region-chip" onclick="removeBlockedRegion('${escapeHtml(name).replace(/'/g, "\\'")}')" title="Klik untuk hapus">${escapeHtml(name)} ✕</span>`
      )
      .join("");
  }

  window.removeBlockedRegion = function (name) {
    const idx = window.selectedFeatureNames.indexOf(name);
    if (idx > -1) window.selectedFeatureNames.splice(idx, 1);
    window.selectedFeatures = window.selectedFeatures.filter(
      (f) => !(f && f.properties && f.properties.NAME_2 === name)
    );
    refreshAllPolygonStyles();
    updateBlockedChips();
    window.autoSaveState();
  };

  window.clearBlockedRegions = function () {
    window.selectedFeatureNames = [];
    window.selectedFeatures = [];
    refreshAllPolygonStyles();
    updateBlockedChips();
    window.autoSaveState();
    showToast("Wilayah terblok dibersihkan");
  };

  // ==================== NODE & LINE RENDERING ====================
  function buildNodeDivIcon(nodeData) {
    const colorHex = getColorHex(nodeData.color);
    if (nodeData.is_connector) {
      const html = `<div style="width:6px;height:6px;background:${colorHex};border-radius:50%;box-shadow:0 1px 3px rgba(0,0,0,0.35);border:1px solid #fff;cursor:move;"></div>`;
      return L.divIcon({
        className: "interactive-node-icon",
        html,
        iconSize: [6, 6],
        iconAnchor: [3, 3],
      });
    }
    if (nodeData.is_gitet) {
      let inner = "";
      if (nodeData.has_gi_nyatu && nodeData.has_trafo) {
        inner = `<div style="width:6px;height:6px;background:#D32F2F;border-radius:50%;display:flex;align-items:center;justify-content:center;">${getTrafoSVG(3.8, 4.8)}</div>`;
      } else if (nodeData.has_gi_nyatu) {
        inner = `<div style="width:6px;height:6px;background:#D32F2F;border-radius:50%;"></div>`;
      } else if (nodeData.has_trafo) {
        inner = getTrafoSVG(5, 6.5);
      }
      const w = nodeData.has_gi_nyatu || nodeData.has_trafo ? 13 : 10.5;
      const h = nodeData.has_gi_nyatu || nodeData.has_trafo ? 10.5 : 8.5;
      const html = `<div style="width:${w}px;height:${h}px;background:#0D47A1;border-radius:2px;box-shadow:0 1px 3px rgba(0,0,0,0.35);border:1px solid rgba(255,255,255,0.85);display:flex;align-items:center;justify-content:center;cursor:move;">${inner}</div>`;
      return L.divIcon({
        className: "interactive-node-icon",
        html,
        iconSize: [w, h],
        iconAnchor: [w / 2, h / 2],
      });
    }
    const inner = nodeData.has_trafo ? getTrafoSVG(5, 6) : "";
    const sz = nodeData.has_trafo ? 10.5 : 7.5;
    const borderCol = nodeData.color === "yellow" ? "rgba(0,0,0,0.35)" : "rgba(255,255,255,0.9)";
    const html = `<div style="width:${sz}px;height:${sz}px;background:${colorHex};border-radius:50%;box-shadow:0 1px 3px rgba(0,0,0,0.35);border:1px solid ${borderCol};display:flex;align-items:center;justify-content:center;cursor:move;">${inner}</div>`;
    return L.divIcon({
      className: "interactive-node-icon",
      html,
      iconSize: [sz, sz],
      iconAnchor: [sz / 2, sz / 2],
    });
  }

  function createLeafletNode(lat, lon, name, isGitet, colorName, isConnector, hasTrafo, hasGiNyatu, customId, categoryLabel) {
    const fLat = parseFloat(lat);
    const fLon = parseFloat(lon);
    if (isNaN(fLat) || isNaN(fLon) || !map) return null;

    const nodeObj = {
      id: customId || "node_" + Date.now() + "_" + Math.floor(Math.random() * 10000),
      name: name || "",
      category: categoryLabel || "",
      lat: fLat,
      lon: fLon,
      is_gitet: !!isGitet,
      is_connector: !!isConnector,
      has_gi_nyatu: !!hasGiNyatu,
      has_trafo: !!hasTrafo,
      color: colorName || (isGitet ? "blue" : "red"),
      marker: null,
      labelMarker: null,
    };

    const marker = L.marker([fLat, fLon], {
      draggable: true,
      icon: buildNodeDivIcon(nodeObj),
    }).addTo(map);

    const cleanName = getCleanName(nodeObj.name);
    if (!nodeObj.is_connector) {
      const catBadge = nodeObj.category ? ` <span style="font-size:10px;color:#007AFF">(${escapeHtml(nodeObj.category)})</span>` : "";
      marker.bindTooltip(`<b>⚡ ${escapeHtml(cleanName)}</b>${catBadge}<br><span style="font-size:10px;color:#666">${fLat.toFixed(4)}, ${fLon.toFixed(4)}</span>`);
    } else {
      marker.bindTooltip("🔘 Connector (Cabang)");
    }

    let labelMarker = null;
    if (!nodeObj.is_connector && cleanName !== "") {
      labelMarker = L.marker([fLat, fLon], {
        interactive: false,
        icon: L.divIcon({
          className: "clean-label-icon",
          html: `<div class="clean-label-text">${escapeHtml(cleanName)}</div>`,
          iconSize: [120, 14],
          iconAnchor: [-7, 7],
        }),
      });
      if (giLabelsVisible) labelMarker.addTo(map);
    }

    nodeObj.marker = marker;
    nodeObj.labelMarker = labelMarker;

    marker.on("click", function (e) {
      L.DomEvent.stopPropagation(e);
      handleNodeInteraction(nodeObj);
    });

    marker.on("drag", function () {
      const pos = marker.getLatLng();
      nodeObj.lat = pos.lat;
      nodeObj.lon = pos.lng;
      if (nodeObj.labelMarker) nodeObj.labelMarker.setLatLng(pos);
      window.drawnLines.forEach((l) => {
        if (l.p1.id === nodeObj.id || l.p2.id === nodeObj.id) {
          window.redrawLine(l);
        }
      });
    });

    marker.on("dragend", function () {
      window.autoSaveState();
    });

    window.allNodes.push(nodeObj);
    return nodeObj;
  }

  function refreshNodeVisual(node) {
    if (!node || !node.marker) return;
    node.marker.setIcon(buildNodeDivIcon(node));
    const cleanName = getCleanName(node.name);
    if (!node.is_connector) {
      const catBadge = node.category ? ` <span style="font-size:10px;color:#007AFF">(${escapeHtml(node.category)})</span>` : "";
      node.marker.setTooltipContent(`<b>⚡ ${escapeHtml(cleanName)}</b>${catBadge}<br><span style="font-size:10px;color:#666">${node.lat.toFixed(4)}, ${node.lon.toFixed(4)}</span>`);
    }
    if (node.labelMarker) {
      map.removeLayer(node.labelMarker);
      node.labelMarker = null;
    }
    if (!node.is_connector && cleanName !== "") {
      node.labelMarker = L.marker([node.lat, node.lon], {
        interactive: false,
        icon: L.divIcon({
          className: "clean-label-icon",
          html: `<div class="clean-label-text">${escapeHtml(cleanName)}</div>`,
          iconSize: [120, 14],
          iconAnchor: [-7, 7],
        }),
      });
      if (giLabelsVisible) node.labelMarker.addTo(map);
    }
    node.marker.setLatLng([node.lat, node.lon]);
    window.drawnLines.forEach((l) => {
      if (l.p1.id === node.id || l.p2.id === node.id) window.redrawLine(l);
    });
    window.autoSaveState();
  }

  function handleNodeInteraction(node) {
    const mode = window.currentDrawMode;
    const cleanName = getCleanName(node.name);

    if (mode === "connect") {
      if (!window.selectedStartNode) {
        window.selectedStartNode = node;
        node.marker.setOpacity(0.5);
        updateStatusUI(`Titik awal: ${cleanName || "Connector"} → Klik node tujuan`);
      } else if (window.selectedStartNode.id === node.id) {
        node.marker.setOpacity(1.0);
        window.selectedStartNode = null;
        updateStatusUI("Koneksi dibatalkan. Pilih node pertama.");
      } else {
        createLineBetweenPoints(
          window.selectedStartNode,
          node,
          window.currentLineType,
          window.currentLineColor
        );
        window.selectedStartNode.marker.setOpacity(1.0);
        window.selectedStartNode = null;
        updateStatusUI(`Garis ditambahkan (${window.drawnLines.length} line)`);
        showToast("Garis transmisi tersambung");
      }
    } else if (mode === "edit") {
      if (node.is_connector) {
        node.color = window.currentLineColor;
        refreshNodeVisual(node);
        showToast("Warna connector diperbarui");
        return;
      }
      openEditNodeModal(node);
    } else if (mode === "delete") {
      deleteNode(node);
    }
  }

  function deleteNode(node) {
    const idx = window.allNodes.findIndex((n) => n.id === node.id);
    if (idx === -1) return;
    if (node.marker) map.removeLayer(node.marker);
    if (node.labelMarker) map.removeLayer(node.labelMarker);

    window.drawnLines = window.drawnLines.filter((l) => {
      const hit = l.p1.id === node.id || l.p2.id === node.id;
      if (hit && l.group) map.removeLayer(l.group);
      return !hit;
    });

    window.allNodes.splice(idx, 1);
    window.autoSaveState();
    updateStatusUI(`Node ${getCleanName(node.name) || "Connector"} dihapus`);
    showToast("Node dihapus");
  }

  window.redrawLine = function (lineObj) {
    if (!map || !lineObj || !lineObj.group) return;
    const p1 = lineObj.p1;
    const p2 = lineObj.p2;
    const colorHex = getColorHex(lineObj.color);
    const isDashed = lineObj.type.includes("dashed");
    const isDouble = lineObj.type.includes("double");

    lineObj.group.clearLayers();
    const opts = { color: colorHex, opacity: 0.95 };
    if (isDashed) opts.dashArray = "6, 5";

    if (!isDouble) {
      opts.weight = 2.2;
      lineObj.group.addLayer(L.polyline([[p1.lat, p1.lon], [p2.lat, p2.lon]], opts));
    } else {
      opts.weight = 1.5;
      const px1 = map.latLngToContainerPoint([p1.lat, p1.lon]);
      const px2 = map.latLngToContainerPoint([p2.lat, p2.lon]);
      const dx = px2.x - px1.x;
      const dy = px2.y - px1.y;
      const len = Math.sqrt(dx * dx + dy * dy) || 1;
      const offset = 2.1;
      const nx = (-dy / len) * offset;
      const ny = (dx / len) * offset;

      const p1a = map.containerPointToLatLng([px1.x + nx, px1.y + ny]);
      const p2a = map.containerPointToLatLng([px2.x + nx, px2.y + ny]);
      const p1b = map.containerPointToLatLng([px1.x - nx, px1.y - ny]);
      const p2b = map.containerPointToLatLng([px2.x - nx, px2.y - ny]);

      lineObj.group.addLayer(L.polyline([[p1a.lat, p1a.lng], [p2a.lat, p2a.lng]], opts));
      lineObj.group.addLayer(L.polyline([[p1b.lat, p1b.lng], [p2b.lat, p2b.lng]], opts));
    }
  };

  function createLineBetweenPoints(p1, p2, type, colorName) {
    if (!map) return;
    const lineId = "line_" + Date.now() + "_" + Math.floor(Math.random() * 1000);
    const group = L.featureGroup().addTo(map);
    const lineObj = { id: lineId, p1, p2, type: type || "double", color: colorName || "red", group };
    window.redrawLine(lineObj);

    group.on("click", function (e) {
      L.DomEvent.stopPropagation(e);
      if (window.currentDrawMode === "delete") {
        map.removeLayer(group);
        window.drawnLines = window.drawnLines.filter((l) => l.id !== lineId);
        window.autoSaveState();
        updateStatusUI("Garis transmisi dihapus");
        showToast("Garis dihapus");
      }
    });

    window.drawnLines.push(lineObj);
    window.autoSaveState();
    updateStatusUI();
  }

  window.undoLastLine = function () {
    if (window.drawnLines.length === 0) {
      showToast("Belum ada garis untuk di-undo");
      return;
    }
    const last = window.drawnLines.pop();
    if (last && last.group) map.removeLayer(last.group);
    window.autoSaveState();
    updateStatusUI("Garis terakhir dibatalkan");
  };

  window.clearAllLines = function () {
    if (window.drawnLines.length === 0) return;
    window.drawnLines.forEach((l) => {
      if (l.group) map.removeLayer(l.group);
    });
    window.drawnLines = [];
    window.autoSaveState();
    updateStatusUI("Semua garis transmisi dihapus");
    showToast("Semua garis dihapus");
  };

  // ==================== iOS MODALS (ADD / EDIT / SEARCH) ====================
  function handleMapAddClick(lat, lon) {
    if (window.currentDrawMode === "add_connector") {
      createLeafletNode(lat, lon, "", false, window.currentLineColor, true, false, false);
      window.autoSaveState();
      updateStatusUI("Connector baru ditambahkan");
      showToast("Connector ditambahkan");
      return;
    }
    const isGitet = window.currentDrawMode === "add_gitet";
    nodeModalContext = {
      mode: "add",
      lat,
      lon,
      isGitet,
      color: window.currentLineColor,
    };
    document.getElementById("node-modal-title").textContent = isGitet ? "Tambah GITET Baru" : "Tambah Node GI Baru";
    document.getElementById("modal-node-name").value = isGitet
      ? `GITET BARU ${window.allNodes.length + 1}`
      : `GI BARU ${window.allNodes.length + 1}`;
    document.getElementById("modal-node-lat").value = lat.toFixed(6);
    document.getElementById("modal-node-lon").value = lon.toFixed(6);
    document.getElementById("modal-is-gitet").checked = isGitet;
    document.getElementById("modal-has-nyatu").checked = false;
    document.getElementById("modal-has-trafo").checked = false;
    toggleGitetNyatuRow();
    setModalColor(window.currentLineColor);
    openModal("node-modal");
  }

  function openEditNodeModal(node) {
    nodeModalContext = {
      mode: "edit",
      node,
      color: node.color || "red",
    };
    document.getElementById("node-modal-title").textContent = `Edit ${getCleanName(node.name)}`;
    document.getElementById("modal-node-name").value = node.name;
    document.getElementById("modal-node-lat").value = node.lat.toFixed(6);
    document.getElementById("modal-node-lon").value = node.lon.toFixed(6);
    document.getElementById("modal-is-gitet").checked = !!node.is_gitet;
    document.getElementById("modal-has-nyatu").checked = !!node.has_gi_nyatu;
    document.getElementById("modal-has-trafo").checked = !!node.has_trafo;
    toggleGitetNyatuRow();
    setModalColor(node.color || "red");
    openModal("node-modal");
  }

  window.toggleGitetNyatuRow = function () {
    const isGitet = document.getElementById("modal-is-gitet").checked;
    document.getElementById("modal-nyatu-row").classList.toggle("hidden", !isGitet);
  };

  window.setModalColor = function (color) {
    if (nodeModalContext) nodeModalContext.color = color;
    document.querySelectorAll("#modal-color-row .swatch-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.mcolor === color);
    });
  };

  window.confirmNodeModal = function () {
    if (!nodeModalContext) return;
    let name = document.getElementById("modal-node-name").value.trim();
    const lat = parseFloat(document.getElementById("modal-node-lat").value);
    const lon = parseFloat(document.getElementById("modal-node-lon").value);
    const isGitet = document.getElementById("modal-is-gitet").checked;
    const hasNyatu = isGitet && document.getElementById("modal-has-nyatu").checked;
    const hasTrafo = document.getElementById("modal-has-trafo").checked;
    const color = nodeModalContext.color || "red";

    if (!name || isNaN(lat) || isNaN(lon)) {
      showToast("Lengkapi nama & koordinat yang valid");
      return;
    }
    if (isGitet && !name.toUpperCase().includes("GITET")) {
      name = "GITET " + name;
    }

    if (nodeModalContext.mode === "add") {
      createLeafletNode(lat, lon, name, isGitet, color, false, hasTrafo, hasNyatu);
      window.autoSaveState();
      updateStatusUI(`Ditambahkan: ${getCleanName(name)}`);
      showToast(`${getCleanName(name)} ditambahkan`);
    } else if (nodeModalContext.mode === "edit" && nodeModalContext.node) {
      const n = nodeModalContext.node;
      n.name = name;
      n.lat = lat;
      n.lon = lon;
      n.is_gitet = isGitet;
      n.has_gi_nyatu = hasNyatu;
      n.has_trafo = hasTrafo;
      n.color = color;
      refreshNodeVisual(n);
      updateStatusUI(`Status ${getCleanName(name)} diperbarui`);
      showToast("Perubahan disimpan");
    }
    closeAllModals();
  };

  window.openQuickSearch = function () {
    openModal("search-modal");
    const inp = document.getElementById("quick-search-input");
    inp.value = "";
    renderSearchResults();
    setTimeout(() => inp.focus(), 60);
  };

  window.renderSearchResults = function () {
    const q = (document.getElementById("quick-search-input").value || "").toLowerCase().trim();
    const listEl = document.getElementById("search-results-list");
    const matches = window.allNodes
      .filter((n) => !n.is_connector && (!q || String(n.name).toLowerCase().includes(q)))
      .slice(0, 40);

    if (matches.length === 0) {
      listEl.innerHTML = '<div class="empty-hint" style="padding:12px;text-align:center;">Tidak ada node cocok</div>';
      return;
    }
    listEl.innerHTML = matches
      .map(
        (n) =>
          `<div class="search-result-item" onclick="flyToNode('${n.id}')">
            <span>${n.is_gitet ? "🟦" : "🟢"} ${escapeHtml(n.name)}</span>
            <span style="font-size:10.5px;color:#8e8e93">${n.lat.toFixed(3)}, ${n.lon.toFixed(3)}</span>
          </div>`
      )
      .join("");
  };

  window.flyToNode = function (nodeId) {
    const n = window.allNodes.find((item) => item.id === nodeId);
    if (!n || !map) return;
    closeAllModals();
    map.flyTo([n.lat, n.lon], Math.max(map.getZoom(), 11), { duration: 0.7 });
    if (n.marker) n.marker.openTooltip();
  };

  function openModal(modalId) {
    document.getElementById("modal-backdrop").classList.remove("hidden");
    ["node-modal", "mapper-modal", "search-modal"].forEach((id) => {
      document.getElementById(id).classList.toggle("hidden", id !== modalId);
    });
  }

  window.closeAllModals = function () {
    document.getElementById("modal-backdrop").classList.add("hidden");
    ["node-modal", "mapper-modal", "search-modal"].forEach((id) => {
      document.getElementById(id).classList.add("hidden");
    });
  };

  // ==================== EXCEL / CSV UPLOAD ENGINE ====================
  function setupDropzone() {
    const dz = document.getElementById("upload-dropzone");
    if (!dz) return;
    ["dragenter", "dragover"].forEach((ev) => {
      dz.addEventListener(ev, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dz.classList.add("dragover");
      });
    });
    ["dragleave", "drop"].forEach((ev) => {
      dz.addEventListener(ev, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dz.classList.remove("dragover");
      });
    });
    dz.addEventListener("drop", (e) => {
      const file = e.dataTransfer?.files?.[0];
      if (file) processUploadedFile(file);
    });
  }

  window.triggerDataUpload = function () {
    const inp = document.getElementById("data-file-input");
    inp.value = "";
    inp.click();
  };

  window.handleDataFileSelect = function (event) {
    const file = event.target.files?.[0];
    if (file) processUploadedFile(file);
  };

  window.setImportMode = function (mode) {
    importMode = mode;
    document.getElementById("import-mode-replace").classList.toggle("active", mode === "replace");
    document.getElementById("import-mode-append").classList.toggle("active", mode === "append");
  };

  function processUploadedFile(file) {
    const name = file.name || "";
    const isCsv = name.toLowerCase().endsWith(".csv");

    if (typeof XLSX !== "undefined") {
      const reader = new FileReader();
      reader.onload = function (e) {
        try {
          const data = new Uint8Array(e.target.result);
          const workbook = XLSX.read(data, { type: "array" });
          const firstSheet = workbook.Sheets[workbook.SheetNames[0]];
          const rows = XLSX.utils.sheet_to_json(firstSheet, { defval: "" });
          handleParsedRows(rows, name);
        } catch (err) {
          console.error(err);
          showToast("Gagal membaca file Excel/CSV");
        }
      };
      reader.readAsArrayBuffer(file);
    } else if (isCsv) {
      // Offline fallback parser for CSV when SheetJS CDN is unavailable
      const reader = new FileReader();
      reader.onload = function (e) {
        const rows = parseSimpleCSV(e.target.result);
        handleParsedRows(rows, name);
      };
      reader.readAsText(file);
    } else {
      showToast("Koneksi internet dibutuhkan untuk membaca .xlsx (atau gunakan .csv)");
    }
  }

  function parseSimpleCSV(text) {
    const lines = String(text || "")
      .split(/\r?\n/)
      .filter((l) => l.trim() !== "");
    if (lines.length < 2) return [];
    const sep = lines[0].includes(";") && !lines[0].includes(",") ? ";" : ",";
    const splitLine = (line) => {
      const out = [];
      let cur = "";
      let inQ = false;
      for (let i = 0; i < line.length; i++) {
        const ch = line[i];
        if (ch === '"') inQ = !inQ;
        else if (ch === sep && !inQ) {
          out.push(cur.trim());
          cur = "";
        } else cur += ch;
      }
      out.push(cur.trim());
      return out;
    };
    const headers = splitLine(lines[0]);
    return lines.slice(1).map((line) => {
      const vals = splitLine(line);
      const obj = {};
      headers.forEach((h, idx) => {
        obj[h] = vals[idx] ?? "";
      });
      return obj;
    });
  }

  function detectColumns(headers) {
    const findMatch = (candidates) => {
      for (const cand of candidates) {
        const exact = headers.find((h) => h.trim().toLowerCase() === cand);
        if (exact) return exact;
      }
      for (const cand of candidates) {
        const partial = headers.find((h) => h.trim().toLowerCase().includes(cand));
        if (partial) return partial;
      }
      return null;
    };

    const nameCol = findMatch(["nama tempat", "nama gi", "nama", "gi", "tempat", "lokasi", "name", "place"]);
    const catCol = findMatch(["kategori", "category", "tipe", "type", "jenis gi", "jenis gardu", "jenis", "klasifikasi"]);
    const voltCol = findMatch(["tegangan", "voltage", "kv", "level tegangan", "level"]);
    const latCol = findMatch(["latitude", "lat", "lintang"]);
    const lonCol = findMatch(["longitude", "lon", "lng", "long", "bujur"]);
    const coordCol = findMatch(["koordinat", "coordinate", "coords", "latlon", "lat,lon", "titik"]);
    return { nameCol, catCol, voltCol, latCol, lonCol, coordCol };
  }

  // Klasifikasi otomatis ikon berdasarkan Kategori / Tegangan / Nama:
  // - GITET (misal GITET 150kV / GITET 500kV) -> Kotak Biru (is_gitet: true, color: "blue")
  // - GI 70kV -> Lingkaran Kuning (is_gitet: false, color: "yellow")
  // - GI 150kV (atau default GI) -> Lingkaran Merah (is_gitet: false, color: "red")
  function classifySubstation(name, categoryRaw, voltageRaw) {
    const catStr = String(categoryRaw || "").trim();
    const voltStr = String(voltageRaw || "").trim();
    const metaStr = (catStr + " " + voltStr).trim();
    const metaUpper = metaStr.toUpperCase();
    const nameUpper = String(name || "").toUpperCase();

    const isGitet = metaUpper ? metaUpper.includes("GITET") : nameUpper.includes("GITET");
    if (isGitet) {
      let label = catStr || "GITET";
      if (voltStr && !label.toUpperCase().includes(voltStr.toUpperCase())) {
        label = `${label} ${voltStr}`.trim();
      } else if (!catStr && /150\s*KV/i.test(nameUpper)) {
        label = "GITET 150kV";
      } else if (!catStr && /500\s*KV/i.test(nameUpper)) {
        label = "GITET 500kV";
      }
      return { is_gitet: true, color: "blue", category: label };
    }

    const is70kV = metaUpper
      ? /(^|[^0-9])70(\s*KV)?([^0-9]|$)/i.test(metaUpper)
      : /(^|[^0-9])70\s*KV([^0-9]|$)/i.test(nameUpper);
    if (is70kV) {
      return {
        is_gitet: false,
        color: "yellow",
        category: catStr ? (voltStr && !catStr.includes("70") ? `${catStr} 70kV` : catStr) : "GI 70kV",
      };
    }

    return {
      is_gitet: false,
      color: "red",
      category: catStr ? (voltStr && !catStr.toUpperCase().includes(voltStr.toUpperCase()) ? `${catStr} ${voltStr}`.trim() : catStr) : "GI 150kV",
    };
  }

  function parseCoordNumber(val) {
    if (typeof val === "number") return val;
    const s = String(val || "").trim().replace(",", ".");
    const num = parseFloat(s);
    return isNaN(num) ? NaN : num;
  }

  function parseCombinedCoord(val) {
    const parts = String(val || "")
      .trim()
      .split(/[,\s;/]+/)
      .filter(Boolean);
    if (parts.length < 2) return [NaN, NaN];
    return [parseCoordNumber(parts[0]), parseCoordNumber(parts[1])];
  }

  function handleParsedRows(rows, filename) {
    if (!rows || rows.length === 0) {
      showToast("File kosong atau tidak memiliki baris data");
      return;
    }
    const headers = Object.keys(rows[0]);
    const det = detectColumns(headers);

    if (det.nameCol && det.latCol && det.lonCol) {
      const items = rows
        .map((r) => ({
          name: String(r[det.nameCol] || "").trim(),
          categoryRaw: det.catCol ? String(r[det.catCol] || "").trim() : "",
          voltageRaw: det.voltCol ? String(r[det.voltCol] || "").trim() : "",
          lat: parseCoordNumber(r[det.latCol]),
          lon: parseCoordNumber(r[det.lonCol]),
        }))
        .filter((x) => x.name && !isNaN(x.lat) && !isNaN(x.lon));
      applyImportedItems(items, filename);
      return;
    }

    if (det.nameCol && det.coordCol && headers.length <= 4) {
      const items = rows
        .map((r) => {
          const [lat, lon] = parseCombinedCoord(r[det.coordCol]);
          return {
            name: String(r[det.nameCol] || "").trim(),
            categoryRaw: det.catCol ? String(r[det.catCol] || "").trim() : "",
            voltageRaw: det.voltCol ? String(r[det.voltCol] || "").trim() : "",
            lat,
            lon,
          };
        })
        .filter((x) => x.name && !isNaN(x.lat) && !isNaN(x.lon));
      applyImportedItems(items, filename);
      return;
    }

    // Open interactive column mapper modal if column names are non-standard
    openColumnMapper(rows, headers, det, filename);
  }

  function openColumnMapper(rows, headers, det, filename) {
    pendingUploadRows = rows;
    pendingUploadFilename = filename;
    document.getElementById("mapper-filename").textContent = filename;

    const fillSelect = (id, selected, allowNone = false) => {
      const sel = document.getElementById(id);
      const noneOpt = allowNone ? `<option value="" ${!selected ? "selected" : ""}>-- Deteksi Otomatis dari Nama --</option>` : "";
      sel.innerHTML =
        noneOpt +
        headers
          .map((h) => `<option value="${escapeHtml(h)}" ${h === selected ? "selected" : ""}>${escapeHtml(h)}</option>`)
          .join("");
    };

    fillSelect("map-col-name", det.nameCol || headers[0]);
    fillSelect("map-col-category", det.catCol || "", true);
    fillSelect("map-col-lat", det.latCol || headers[1] || headers[0]);
    fillSelect("map-col-lon", det.lonCol || headers[2] || headers[1] || headers[0]);
    fillSelect("map-col-coord", det.coordCol || headers[1] || headers[0]);

    const fmt = !det.latCol && (det.coordCol || headers.length === 2) ? "combined" : "separate";
    document.getElementById("map-coord-format").value = fmt;
    toggleMapperCoordMode();

    // Render 4-row preview
    const previewRows = rows.slice(0, 4);
    const ths = headers.map((h) => `<th>${escapeHtml(h)}</th>`).join("");
    const trs = previewRows
      .map((r) => `<tr>${headers.map((h) => `<td>${escapeHtml(r[h])}</td>`).join("")}</tr>`)
      .join("");
    document.getElementById("mapper-preview").innerHTML = `<table><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table>`;

    openModal("mapper-modal");
  }

  window.toggleMapperCoordMode = function () {
    const fmt = document.getElementById("map-coord-format").value;
    document.getElementById("mapper-separate-cols").classList.toggle("hidden", fmt === "combined");
    document.getElementById("mapper-combined-col").classList.toggle("hidden", fmt !== "combined");
  };

  window.confirmColumnMapping = function () {
    if (!pendingUploadRows) return;
    const nameCol = document.getElementById("map-col-name").value;
    const catCol = document.getElementById("map-col-category").value;
    const fmt = document.getElementById("map-coord-format").value;
    let items = [];

    if (fmt === "combined") {
      const coordCol = document.getElementById("map-col-coord").value;
      items = pendingUploadRows
        .map((r) => {
          const [lat, lon] = parseCombinedCoord(r[coordCol]);
          return {
            name: String(r[nameCol] || "").trim(),
            categoryRaw: catCol ? String(r[catCol] || "").trim() : "",
            voltageRaw: "",
            lat,
            lon,
          };
        })
        .filter((x) => x.name && !isNaN(x.lat) && !isNaN(x.lon));
    } else {
      const latCol = document.getElementById("map-col-lat").value;
      const lonCol = document.getElementById("map-col-lon").value;
      items = pendingUploadRows
        .map((r) => ({
          name: String(r[nameCol] || "").trim(),
          categoryRaw: catCol ? String(r[catCol] || "").trim() : "",
          voltageRaw: "",
          lat: parseCoordNumber(r[latCol]),
          lon: parseCoordNumber(r[lonCol]),
        }))
        .filter((x) => x.name && !isNaN(x.lat) && !isNaN(x.lon));
    }

    closeAllModals();
    applyImportedItems(items, pendingUploadFilename);
    pendingUploadRows = null;
  };

  function applyImportedItems(items, sourceLabel) {
    if (!items || items.length === 0) {
      showToast("Tidak ditemukan baris dengan koordinat valid");
      return;
    }

    if (importMode === "replace") {
      clearNodesAndLines();
    }

    let countGitet = 0;
    let countGiRed = 0;
    let countGiYellow = 0;

    items.forEach((it) => {
      const cls = classifySubstation(it.name, it.categoryRaw, it.voltageRaw);
      if (cls.is_gitet) countGitet++;
      else if (cls.color === "yellow") countGiYellow++;
      else countGiRed++;

      createLeafletNode(it.lat, it.lon, it.name, cls.is_gitet, cls.color, false, false, false, null, cls.category);
    });

    window.autoSaveState();
    fitAllNodes();
    document.getElementById("active-dataset-badge").textContent = sourceLabel;
    document.getElementById("upload-summary-text").textContent =
      `Dimuat ${items.length} titik dari "${sourceLabel}" (${countGitet} GITET Biru, ${countGiRed} GI 150kV Merah, ${countGiYellow} GI 70kV Kuning). Total aktif: ${window.allNodes.length} node.`;
    updateStatusUI(`Dimuat ${items.length} titik dari ${sourceLabel}`);
    showToast(`✅ ${items.length} titik (${countGitet} GITET, ${countGiRed} GI 150kV, ${countGiYellow} GI 70kV)`);
  }

  window.downloadTemplateCSV = function () {
    const csv = [
      "Nama Tempat,Kategori,Latitude,Longitude",
      "GI BEKASI,GI 150kV,-6.2383,106.9756",
      "GI PLERED,GI 70kV,-6.6345,107.3812",
      "GITET CIBATU,GITET 150kV,-6.3769,107.1607",
    ].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "template_koordinat_tempat.csv";
    a.click();
    URL.revokeObjectURL(url);
    showToast("Template CSV diunduh");
  };

  window.loadDefaultReferenceData = function () {
    clearNodesAndLines();
    const refs = window.PLN_DEFAULT_GIS || [];
    refs.forEach((gi) => {
      createLeafletNode(gi.lat, gi.lon, gi.name, gi.is_gitet, "red", false, gi.has_trafo, gi.has_gi_nyatu);
    });
    window.autoSaveState();
    fitAllNodes();
    document.getElementById("active-dataset-badge").textContent = "Referensi Bawaan";
    document.getElementById("upload-summary-text").textContent =
      `Menampilkan ${refs.length} node referensi dari GI_Map_Interactive.html.`;
    updateStatusUI(`Data referensi dimuat (${refs.length} node)`);
    showToast(`Data referensi dimuat (${refs.length} node)`);
  };

  // ==================== STATE PERSISTENCE & JSON ====================
  function clearNodesAndLines() {
    window.allNodes.forEach((n) => {
      if (n.marker) map.removeLayer(n.marker);
      if (n.labelMarker) map.removeLayer(n.labelMarker);
    });
    window.drawnLines.forEach((l) => {
      if (l.group) map.removeLayer(l.group);
    });
    window.allNodes = [];
    window.drawnLines = [];
    window.selectedStartNode = null;
  }

  function serializeState() {
    return {
      timestamp: Date.now(),
      selectedFeatureNames: window.selectedFeatureNames,
      nodes: window.allNodes.map((n) => ({
        id: n.id,
        name: n.name,
        category: n.category || "",
        lat: n.lat,
        lon: n.lon,
        is_gitet: n.is_gitet,
        is_connector: n.is_connector,
        has_gi_nyatu: n.has_gi_nyatu,
        has_trafo: n.has_trafo,
        color: n.color,
      })),
      lines: window.drawnLines.map((l) => ({
        id: l.id,
        p1_id: l.p1.id,
        p2_id: l.p2.id,
        type: l.type,
        color: l.color,
      })),
    };
  }

  window.autoSaveState = function () {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(serializeState()));
    } catch (e) {
      console.error("Error saving state:", e);
    }
    updateStatusUI();
  };

  window.saveStateToLocalStorage = function () {
    window.autoSaveState();
    showToast("💾 State tersimpan ke browser");
  };

  window.loadState = function (stateObj) {
    if (!map || !stateObj) return;
    clearNodesAndLines();

    const idMap = {};
    (stateObj.nodes || []).forEach((nData) => {
      const nodeObj = createLeafletNode(
        nData.lat,
        nData.lon,
        nData.name,
        nData.is_gitet,
        nData.color,
        nData.is_connector,
        nData.has_trafo,
        nData.has_gi_nyatu,
        nData.id,
        nData.category
      );
      if (nodeObj) idMap[nodeObj.id] = nodeObj;
    });

    (stateObj.lines || []).forEach((lData) => {
      const p1 = idMap[lData.p1_id];
      const p2 = idMap[lData.p2_id];
      if (p1 && p2) createLineBetweenPoints(p1, p2, lData.type, lData.color);
    });

    if (Array.isArray(stateObj.selectedFeatureNames)) {
      window.selectedFeatureNames = stateObj.selectedFeatureNames;
      syncSelectedFeaturesFromMap();
      refreshAllPolygonStyles();
      updateBlockedChips();
    }

    window.autoSaveState();
    fitAllNodes();
    updateStatusUI(`Dipulihkan: ${window.allNodes.length} node`);
  };

  function restoreOrLoadDefaultData() {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      try {
        const parsed = JSON.parse(raw);
        if (parsed && Array.isArray(parsed.nodes) && parsed.nodes.length > 0) {
          window.loadState(parsed);
          return;
        }
      } catch (e) {
        console.error("Error loading saved state:", e);
      }
    }
    loadDefaultReferenceData();
  }

  window.exportTopologyJSON = function () {
    const blob = new Blob([JSON.stringify(serializeState(), null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "Topologi_PLN_Backup.json";
    a.click();
    URL.revokeObjectURL(url);
    showToast("Backup JSON diunduh");
  };

  window.triggerJSONUpload = function () {
    const inp = document.getElementById("json-file-input");
    inp.value = "";
    inp.click();
  };

  window.importTopologyJSON = function (event) {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = function (e) {
      try {
        const obj = JSON.parse(e.target.result);
        window.loadState(obj);
        showToast("Backup JSON dipulihkan");
      } catch (err) {
        showToast("File JSON tidak valid");
      }
    };
    reader.readAsText(file);
  };

  window.resetToDefaultState = function () {
    localStorage.removeItem(STORAGE_KEY);
    window.clearBlockedRegions();
    loadDefaultReferenceData();
    showToast("Cache direset ke data referensi");
  };

  // ==================== UI NAVIGATION & MAP CONTROLS ====================
  window.switchTab = function (tabName) {
    document.querySelectorAll(".ios-sheet > .ios-segmented .seg-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tabName);
    });
    document.querySelectorAll(".tab-pane").forEach((pane) => {
      pane.classList.toggle("active", pane.id === "tab-" + tabName);
    });
  };

  window.toggleSheet = function (forceOpen) {
    const sheet = document.getElementById("main-sheet");
    const reopen = document.getElementById("reopen-sheet-btn");
    const shouldOpen = typeof forceOpen === "boolean" ? forceOpen : sheet.classList.contains("collapsed");
    sheet.classList.toggle("collapsed", !shouldOpen);
    reopen.classList.toggle("hidden", shouldOpen);
  };

  window.setDrawMode = function (mode) {
    window.currentDrawMode = mode;
    if (window.selectedStartNode) {
      window.selectedStartNode.marker.setOpacity(1.0);
      window.selectedStartNode = null;
    }

    document.querySelectorAll(".ios-tool-btn").forEach((b) => b.classList.remove("active"));
    const mapBtns = {
      connect: "btn-mode-connect",
      add_connector: "btn-mode-connector",
      add_node: "btn-mode-node",
      add_gitet: "btn-mode-gitet",
      edit: "btn-mode-edit",
      block: "btn-mode-block",
      delete: "btn-mode-delete",
    };
    const btnEl = document.getElementById(mapBtns[mode]);
    if (btnEl) btnEl.classList.add("active");

    document.getElementById("line-type-card").classList.toggle("hidden", mode !== "connect");
    document.getElementById("color-picker-card").classList.toggle(
      "hidden",
      !["connect", "add_connector", "add_node", "add_gitet", "edit"].includes(mode)
    );

    const labels = {
      connect: ["Hubungkan", "Klik node pertama lalu node kedua untuk menyambungkan garis"],
      add_connector: ["Connector", "Klik area peta untuk menambah titik cabang connector"],
      add_node: ["Tambah GI", "Klik area peta untuk menempatkan Node GI baru"],
      add_gitet: ["Tambah GITET", "Klik area peta untuk menempatkan GITET baru"],
      edit: ["Edit Node", "Klik node GI/GITET untuk mengubah status, trafo, atau warna"],
      block: ["Blok Wilayah", "Klik poligon kabupaten/kota untuk memblok wilayah ekspor"],
      delete: ["Hapus", "Klik node, connector, atau garis untuk langsung menghapus"],
    };
    const [shortLabel, hint] = labels[mode] || ["Aktif", ""];
    document.getElementById("stat-mode").textContent = "Mode: " + shortLabel;
    updateStatusUI(hint);
  };

  window.setLineColor = function (color) {
    window.currentLineColor = color;
    document.querySelectorAll("#color-picker-card .swatch-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.color === color);
    });
  };

  window.setBasemap = function (style) {
    document.getElementById("basemap-btn-clean").classList.toggle("active", style === "clean");
    document.getElementById("basemap-btn-street").classList.toggle("active", style === "street");
    if (style === "street") {
      document.body.classList.remove("basemap-clean");
      document.body.classList.add("basemap-street");
      if (streetTileLayer && !map.hasLayer(streetTileLayer)) streetTileLayer.addTo(map);
    } else {
      document.body.classList.add("basemap-clean");
      document.body.classList.remove("basemap-street");
      if (streetTileLayer && map.hasLayer(streetTileLayer)) map.removeLayer(streetTileLayer);
    }
    refreshAllPolygonStyles();
  };

  window.toggleMapLayer = function (key, visible) {
    if (!map) return;
    if (key === "polygons" && kabupatenLayer) {
      polygonsVisible = visible;
      if (visible) kabupatenLayer.addTo(map);
      else map.removeLayer(kabupatenLayer);
    } else if (key === "kabLabels" && kabLabelsGroup) {
      if (visible) kabLabelsGroup.addTo(map);
      else map.removeLayer(kabLabelsGroup);
    } else if (key === "kotaLabels" && kotaLabelsGroup) {
      if (visible) kotaLabelsGroup.addTo(map);
      else map.removeLayer(kotaLabelsGroup);
    } else if (key === "giLabels") {
      giLabelsVisible = visible;
      window.allNodes.forEach((n) => {
        if (!n.labelMarker) return;
        if (visible) n.labelMarker.addTo(map);
        else map.removeLayer(n.labelMarker);
      });
    }
  };

  window.zoomInMap = () => map && map.zoomIn();
  window.zoomOutMap = () => map && map.zoomOut();

  window.fitAllNodes = function () {
    if (!map) return;
    if (window.allNodes.length === 0) {
      map.setView(DEFAULT_CENTER, DEFAULT_ZOOM);
      return;
    }
    const coords = window.allNodes.map((n) => [n.lat, n.lon]);
    const sheet = document.getElementById("main-sheet");
    const isDesktopSheetOpen =
      window.innerWidth > 720 && sheet && !sheet.classList.contains("collapsed");
    if (isDesktopSheetOpen) {
      map.fitBounds(coords, {
        paddingTopLeft: [405, 80],
        paddingBottomRight: [75, 35],
      });
    } else {
      map.fitBounds(coords, { padding: [50, 50] });
    }
  };

  window.togglePanSliders = function () {
    const v = document.getElementById("vertical-slider-wrap");
    const h = document.getElementById("horizontal-slider-wrap");
    const btn = document.getElementById("btn-toggle-sliders");
    const show = v.classList.contains("hidden");
    v.classList.toggle("hidden", !show);
    h.classList.toggle("hidden", !show);
    btn.classList.toggle("active", show);
  };

  window.onPanSliderChange = function () {
    const valX = parseFloat(document.getElementById("slider-pan-x").value);
    const valY = parseFloat(document.getElementById("slider-pan-y").value);
    if (map) map.panBy([valX - lastPanX, -(valY - lastPanY)], { animate: false });
    lastPanX = valX;
    lastPanY = valY;
  };

  // ==================== EXPORT SVG & PNG (VISIO PRO) ====================
  function syncSelectedFeaturesFromMap() {
    if (!kabupatenLayer) return;
    const wanted = new Set(window.selectedFeatureNames.map((n) => String(n).trim()));
    const feats = [];
    kabupatenLayer.eachLayer((layer) => {
      const name = layer?.feature?.properties?.NAME_2;
      if (name && wanted.has(String(name).trim())) feats.push(layer.feature);
    });
    window.selectedFeatures = feats;
  }

  function getBoundsAndScaler(width, height, padding) {
    const lons = [];
    const lats = [];
    window.selectedFeatures.forEach((f) => {
      const coords =
        f.geometry.type === "Polygon"
          ? f.geometry.coordinates[0]
          : f.geometry.coordinates.flatMap((p) => p[0]);
      coords.forEach((pt) => {
        lons.push(pt[0]);
        lats.push(pt[1]);
      });
    });
    window.allNodes.forEach((n) => {
      lons.push(n.lon);
      lats.push(n.lat);
    });
    window.drawnLines.forEach((l) => {
      lons.push(l.p1.lon, l.p2.lon);
      lats.push(l.p1.lat, l.p2.lat);
    });

    const minLon = lons.length ? Math.min(...lons) : 105;
    const maxLon = lons.length ? Math.max(...lons) : 114;
    const minLat = lats.length ? Math.min(...lats) : -8.5;
    const maxLat = lats.length ? Math.max(...lats) : -6.0;

    const midLat = (minLat + maxLat) / 2;
    const cosLat = Math.cos((midLat * Math.PI) / 180.0);
    const spanX = Math.max((maxLon - minLon) * cosLat, 0.01);
    const spanY = Math.max(maxLat - minLat, 0.01);

    const availW = width - 2 * padding;
    const availH = height - 2 * padding;
    const scale = Math.min(availW / spanX, availH / spanY);
    const offsetX = padding + (availW - spanX * scale) / 2;
    const offsetY = padding + (availH - spanY * scale) / 2;

    return {
      scaleX: (lon) => offsetX + (lon - minLon) * cosLat * scale,
      scaleY: (lat) => offsetY + (maxLat - lat) * scale,
      selectedGIs: window.allNodes,
    };
  }

  window.downloadBlockedSVG = function () {
    syncSelectedFeaturesFromMap();
    const sizePreset = document.getElementById("export-size-preset")?.value || "slim";
    const includeLabels = document.getElementById("export-include-labels")?.checked ?? true;
    const whiteHalo = document.getElementById("export-white-halo")?.checked ?? true;

    const width = 2400, height = 1500, padding = 70;
    const { scaleX, scaleY, selectedGIs } = getBoundsAndScaler(width, height, padding);

    let p = {
      lineSingle: 0.95, lineDouble: 0.75, doubleOffset: 1.2,
      gitetW: 6.5, gitetH: 5.2, gitetNyatuR: 1.5, giR: 1.75, connR: 1.0,
      trafoR: 0.75, trafoStroke: 0.35, polyBorder: 0.5, fontSize: "3.5pt",
      textOffsetX: 3.8, textOffsetY: 1.2,
    };
    if (sizePreset === "ultra") {
      p = {
        lineSingle: 0.75, lineDouble: 0.6, doubleOffset: 0.9,
        gitetW: 5.0, gitetH: 4.0, gitetNyatuR: 1.2, giR: 1.35, connR: 0.8,
        trafoR: 0.6, trafoStroke: 0.3, polyBorder: 0.4, fontSize: "2.8pt",
        textOffsetX: 3.0, textOffsetY: 1.0,
      };
    } else if (sizePreset === "standard") {
      p = {
        lineSingle: 1.4, lineDouble: 1.1, doubleOffset: 1.8,
        gitetW: 9.0, gitetH: 7.2, gitetNyatuR: 2.2, giR: 2.4, connR: 1.5,
        trafoR: 1.0, trafoStroke: 0.45, polyBorder: 0.8, fontSize: "4.5pt",
        textOffsetX: 5.0, textOffsetY: 1.5,
      };
    }

    let svg = '<?xml version="1.0" encoding="utf-8" standalone="no"?>\n';
    svg += `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">`;
    svg += '<defs><style type="text/css">.visio-label { font-family: "Segoe UI", Arial, sans-serif; font-weight: bold; }</style></defs>';
    svg += `<g id="visio-background-layer"><rect width="${width}" height="${height}" fill="white"/></g>`;

    svg += '<g id="visio-polygon-group">';
    window.selectedFeatures.forEach((f) => {
      const drawPoly = (ring) => {
        const pts = ring.map((pt) => `${scaleX(pt[0]).toFixed(2)},${scaleY(pt[1]).toFixed(2)}`).join(" ");
        svg += `<polygon points="${pts}" fill="#ADADAD" stroke="#8D8D8D" stroke-width="${p.polyBorder}" fill-opacity="0.95"/>`;
      };
      if (f.geometry.type === "Polygon") drawPoly(f.geometry.coordinates[0]);
      else f.geometry.coordinates.forEach((part) => drawPoly(part[0]));
    });
    svg += "</g>";

    svg += '<g id="visio-connectors-group" stroke-linecap="round" stroke-linejoin="round">';
    window.drawnLines.forEach((l) => {
      const x1 = scaleX(l.p1.lon), y1 = scaleY(l.p1.lat);
      const x2 = scaleX(l.p2.lon), y2 = scaleY(l.p2.lat);
      const cHex = getColorHex(l.color);
      const dash = l.type.includes("dashed") ? ' stroke-dasharray="4,4"' : "";
      if (!l.type.includes("double")) {
        svg += `<line x1="${x1.toFixed(2)}" y1="${y1.toFixed(2)}" x2="${x2.toFixed(2)}" y2="${y2.toFixed(2)}" stroke="${cHex}" stroke-width="${p.lineSingle}"${dash}/>`;
      } else {
        const dx = x2 - x1, dy = y2 - y1;
        const len = Math.sqrt(dx * dx + dy * dy) || 1;
        const nx = (-dy / len) * p.doubleOffset, ny = (dx / len) * p.doubleOffset;
        svg += `<line x1="${(x1 + nx).toFixed(2)}" y1="${(y1 + ny).toFixed(2)}" x2="${(x2 + nx).toFixed(2)}" y2="${(y2 + ny).toFixed(2)}" stroke="${cHex}" stroke-width="${p.lineDouble}"${dash}/>`;
        svg += `<line x1="${(x1 - nx).toFixed(2)}" y1="${(y1 - ny).toFixed(2)}" x2="${(x2 - nx).toFixed(2)}" y2="${(y2 - ny).toFixed(2)}" stroke="${cHex}" stroke-width="${p.lineDouble}"${dash}/>`;
      }
    });
    svg += "</g>";

    const rendered = [];
    svg += '<g id="visio-nodes-group">';
    selectedGIs.forEach((gi) => {
      const cx = scaleX(gi.lon), cy = scaleY(gi.lat);
      const cHex = getColorHex(gi.color);
      const cleanName = getCleanName(gi.name);
      rendered.push({ cx, cy, name: cleanName, is_connector: gi.is_connector });

      if (gi.is_gitet) {
        svg += `<rect x="${(cx - p.gitetW / 2).toFixed(2)}" y="${(cy - p.gitetH / 2).toFixed(2)}" width="${p.gitetW}" height="${p.gitetH}" rx="0.6" fill="#0D47A1"/>`;
        if (gi.has_gi_nyatu) svg += `<circle cx="${cx.toFixed(2)}" cy="${cy.toFixed(2)}" r="${p.gitetNyatuR}" fill="#D32F2F"/>`;
        if (gi.has_trafo) {
          const to = p.trafoR * 0.9;
          svg += `<circle cx="${cx.toFixed(2)}" cy="${(cy - to).toFixed(2)}" r="${p.trafoR}" fill="none" stroke="#000" stroke-width="${p.trafoStroke}"/>`;
          svg += `<circle cx="${cx.toFixed(2)}" cy="${(cy + to).toFixed(2)}" r="${p.trafoR}" fill="none" stroke="#000" stroke-width="${p.trafoStroke}"/>`;
        }
      } else if (gi.is_connector) {
        svg += `<circle cx="${cx.toFixed(2)}" cy="${cy.toFixed(2)}" r="${p.connR}" fill="${cHex}"/>`;
      } else {
        svg += `<circle cx="${cx.toFixed(2)}" cy="${cy.toFixed(2)}" r="${p.giR}" fill="${cHex}"/>`;
        if (gi.has_trafo) {
          const to = p.trafoR * 0.85;
          svg += `<circle cx="${cx.toFixed(2)}" cy="${(cy - to).toFixed(2)}" r="${p.trafoR}" fill="none" stroke="#000" stroke-width="${p.trafoStroke}"/>`;
          svg += `<circle cx="${cx.toFixed(2)}" cy="${(cy + to).toFixed(2)}" r="${p.trafoR}" fill="none" stroke="#000" stroke-width="${p.trafoStroke}"/>`;
        }
      }
    });
    svg += "</g>";

    if (includeLabels) {
      svg += '<g id="visio-labels-group">';
      rendered.forEach((np, i) => {
        if (np.is_connector || !np.name) return;
        const hasRight = rendered.some((o, j) => j !== i && o.cx - np.cx > 0 && o.cx - np.cx < 35 && Math.abs(o.cy - np.cy) < 8);
        const tx = hasRight ? np.cx : np.cx + p.textOffsetX;
        const ty = hasRight ? np.cy - 3.2 : np.cy + p.textOffsetY;
        const anchor = hasRight ? "middle" : "start";
        const halo = whiteHalo ? ' stroke="white" stroke-width="1.4" stroke-linejoin="round" paint-order="stroke fill"' : "";
        svg += `<text class="visio-label" x="${tx.toFixed(2)}" y="${ty.toFixed(2)}" text-anchor="${anchor}" font-size="${p.fontSize}" fill="#000000"${halo}>${escapeHtml(np.name)}</text>`;
      });
      svg += "</g>";
    }

    svg += "</svg>";
    const blob = new Blob([svg], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "Peta_Topologi_PLN_Visio.svg";
    a.click();
    URL.revokeObjectURL(url);
    showToast(`📐 SVG berhasil diunduh (${selectedGIs.length} node)`);
  };

  window.downloadBlockedPNG = function () {
    syncSelectedFeaturesFromMap();
    const width = 3600, height = 2250, padding = 100;
    const { scaleX, scaleY, selectedGIs } = getBoundsAndScaler(width, height, padding);

    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");

    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, width, height);

    window.selectedFeatures.forEach((f) => {
      const drawPoly = (ring) => {
        ctx.beginPath();
        ctx.moveTo(scaleX(ring[0][0]), scaleY(ring[0][1]));
        for (let i = 1; i < ring.length; i++) ctx.lineTo(scaleX(ring[i][0]), scaleY(ring[i][1]));
        ctx.closePath();
        ctx.fillStyle = "#ADADAD";
        ctx.fill();
        ctx.strokeStyle = "#8D8D8D";
        ctx.lineWidth = 1.2;
        ctx.stroke();
      };
      if (f.geometry.type === "Polygon") drawPoly(f.geometry.coordinates[0]);
      else f.geometry.coordinates.forEach((p) => drawPoly(p[0]));
    });

    window.drawnLines.forEach((l) => {
      const x1 = scaleX(l.p1.lon), y1 = scaleY(l.p1.lat);
      const x2 = scaleX(l.p2.lon), y2 = scaleY(l.p2.lat);
      const cHex = getColorHex(l.color);
      ctx.setLineDash(l.type.includes("dashed") ? [8, 8] : []);
      ctx.strokeStyle = cHex;

      if (!l.type.includes("double")) {
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.lineWidth = 2.6;
        ctx.stroke();
      } else {
        const dx = x2 - x1, dy = y2 - y1;
        const len = Math.sqrt(dx * dx + dy * dy) || 1;
        const nx = (-dy / len) * 2.5, ny = (dx / len) * 2.5;
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(x1 + nx, y1 + ny);
        ctx.lineTo(x2 + nx, y2 + ny);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(x1 - nx, y1 - ny);
        ctx.lineTo(x2 - nx, y2 - ny);
        ctx.stroke();
      }
    });
    ctx.setLineDash([]);

    selectedGIs.forEach((gi) => {
      const cx = scaleX(gi.lon), cy = scaleY(gi.lat);
      const cHex = getColorHex(gi.color);
      if (gi.is_gitet) {
        ctx.fillStyle = "#0D47A1";
        ctx.fillRect(cx - 5, cy - 4, 10, 8);
        if (gi.has_gi_nyatu) {
          ctx.beginPath();
          ctx.arc(cx, cy, 2.5, 0, Math.PI * 2);
          ctx.fillStyle = "#D32F2F";
          ctx.fill();
        }
      } else if (gi.is_connector) {
        ctx.beginPath();
        ctx.arc(cx, cy, 2.2, 0, Math.PI * 2);
        ctx.fillStyle = cHex;
        ctx.fill();
      } else {
        ctx.beginPath();
        ctx.arc(cx, cy, 3.8, 0, Math.PI * 2);
        ctx.fillStyle = cHex;
        ctx.fill();
      }
      const cleanName = getCleanName(gi.name);
      if (!gi.is_connector && cleanName) {
        ctx.font = "bold 10px -apple-system, 'Segoe UI', Arial, sans-serif";
        ctx.strokeStyle = "white";
        ctx.lineWidth = 3;
        ctx.strokeText(cleanName, cx + 8, cy + 3);
        ctx.fillStyle = "#000000";
        ctx.fillText(cleanName, cx + 8, cy + 3);
      }
    });

    canvas.toBlob((blob) => {
      if (!blob) return showToast("Gagal membuat PNG");
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "Peta_Topologi_PLN_HD.png";
      a.click();
      URL.revokeObjectURL(url);
      showToast("📸 PNG HD berhasil diunduh");
    }, "image/png");
  };

  document.addEventListener("DOMContentLoaded", initMap);
})();
