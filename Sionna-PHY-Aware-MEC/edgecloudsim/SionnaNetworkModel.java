/* SPDX-License-Identifier: GPL-3.0-or-later */
/*
 * Title:        EdgeCloudSim - Sionna PHY-aware network model (course-project extension)
 *
 * Description:
 * Extends the tutorial-3 network model with a site-specific physical layer that was
 * computed offline with NVIDIA Sionna (RT ray tracing + SYS link adaptation).
 *
 * For every (mobile device, access point) pair a user position is drawn from the
 * Sionna rate table of that access point. The table gives the post-link-adaptation
 * spectral efficiency SE_eff = Qm * R * (1 - BLER) and an outage flag.
 *
 *   WLAN delay  = D / ( r_emp(n) * 3 * SE_eff / SE_ref )      (n = active WLAN users)
 *   WLAN delay  = 0  (=> failure)                              if the radio link is in outage
 *
 * r_emp(n) is EdgeCloudSim's measured per-client throughput, so the contention model of
 * the original simulator is preserved and only the per-user radio quality is added.
 * WAN (cloud) and MAN delays are unchanged by default, i.e. the cloud is assumed to be
 * reachable over a separate macro / fibre backhaul even when the small-cell link is in outage.
 *
 * Ablation switch (added in the review):
 *   -Dsionna.cloudViaRadio=true   the cloud path also starts on the same small-cell radio link,
 *                                 so a device in radio outage can reach neither edge nor cloud.
 *
 * Student: Abdalrheem Hasan Mohammad Salah - An-Najah National University
 */
package edu.boun.edgecloudsim.applications.tutorial3;

import java.io.BufferedReader;
import java.io.FileReader;
import java.util.ArrayList;
import java.util.List;

import org.cloudbus.cloudsim.core.CloudSim;

import edu.boun.edgecloudsim.core.SimManager;
import edu.boun.edgecloudsim.core.SimSettings;
import edu.boun.edgecloudsim.edge_client.Task;
import edu.boun.edgecloudsim.utils.Location;
import edu.boun.edgecloudsim.utils.SimLogger;

public class SionnaNetworkModel extends SampleNetworkModel {

	/** One row of the Sionna rate table. */
	public static final class RadioLink {
		public final double sinrDlDb, sinrUlDb, factorDl, factorUl, blerUl, blerDl;
		public final boolean outage;
		RadioLink(double sdl, double sul, double fdl, double ful, double bdl, double bul, boolean out) {
			sinrDlDb = sdl; sinrUlDb = sul; factorDl = fdl; factorUl = ful; blerDl = bdl; blerUl = bul; outage = out;
		}
	}

	private static List<List<RadioLink>> table;   // [apId] -> samples
	/** If true, cloud traffic also uses the device's small-cell link (outage => WAN failure). */
	public static final boolean CLOUD_VIA_RADIO = Boolean.getBoolean("sionna.cloudViaRadio");
	private static long seed = 1;

	public SionnaNetworkModel(int numberOfMobileDevices, String simScenario, String rateTableFile, int iteration) {
		super(numberOfMobileDevices, simScenario);
		seed = 1000003L * iteration + 17;
		loadTable(rateTableFile);
	}

	private static synchronized void loadTable(String file) {
		int numAp = SimSettings.getInstance().getNumOfEdgeDatacenters();
		table = new ArrayList<>();
		for (int i = 0; i < numAp; i++) table.add(new ArrayList<>());
		try (BufferedReader br = new BufferedReader(new FileReader(file))) {
			String line = br.readLine(); // header
			while ((line = br.readLine()) != null) {
				String[] c = line.split(",");
				int ap = Integer.parseInt(c[0].trim());
				if (ap < 0 || ap >= numAp) continue;
				table.get(ap).add(new RadioLink(
						Double.parseDouble(c[4]), Double.parseDouble(c[5]),
						Double.parseDouble(c[12]), Double.parseDouble(c[13]),
						Double.parseDouble(c[8]), Double.parseDouble(c[9]),
						Integer.parseInt(c[14].trim()) == 1));
			}
		} catch (Exception e) {
			SimLogger.printLine("Cannot read Sionna rate table " + file + ": " + e);
			System.exit(1);
		}
		SimLogger.printLine("Sionna rate table loaded: " + file + (CLOUD_VIA_RADIO ? " (cloud via radio)" : ""));
	}

	/** Deterministic position of a device inside the coverage area of its current AP. */
	public static RadioLink getLink(int deviceId, int apId) {
		List<RadioLink> rows = table.get(apId);
		long h = (deviceId * 0x9E3779B97F4A7C15L) ^ (apId * 0xC2B2AE3D27D4EB4FL) ^ seed;
		h ^= (h >>> 31); h *= 0xBF58476D1CE4E5B9L; h ^= (h >>> 29);
		int idx = (int) Math.floorMod(h, (long) rows.size());
		return rows.get(idx);
	}

	/** Radio link of a device at the current simulation time. */
	public static RadioLink getCurrentLink(int deviceId) {
		Location loc = SimManager.getInstance().getMobilityModel().getLocation(deviceId, CloudSim.clock());
		return getLink(deviceId, loc.getServingWlanId());
	}

	@Override
	public double getUploadDelay(int sourceDeviceId, int destDeviceId, Task task) {
		double delay = super.getUploadDelay(sourceDeviceId, destDeviceId, task);
		if (destDeviceId == SimSettings.GENERIC_EDGE_DEVICE_ID && sourceDeviceId != destDeviceId) {
			RadioLink l = getCurrentLink(sourceDeviceId);
			if (l.outage || l.factorUl <= 0) return 0;      // radio outage -> network failure
			if (delay > 0) delay = delay / l.factorUl;
		} else if (CLOUD_VIA_RADIO && destDeviceId == SimSettings.CLOUD_DATACENTER_ID) {
			RadioLink l = getCurrentLink(sourceDeviceId);
			if (l.outage || l.factorUl <= 0) return 0;      // no radio access -> no cloud either
		}
		return delay;
	}

	@Override
	public double getDownloadDelay(int sourceDeviceId, int destDeviceId, Task task) {
		double delay = super.getDownloadDelay(sourceDeviceId, destDeviceId, task);
		boolean manRelay = (sourceDeviceId == destDeviceId && sourceDeviceId == SimSettings.GENERIC_EDGE_DEVICE_ID);
		if (!manRelay && sourceDeviceId != SimSettings.CLOUD_DATACENTER_ID) {
			RadioLink l = getCurrentLink(destDeviceId);
			if (l.outage || l.factorDl <= 0) return 0;
			if (delay > 0) delay = delay / l.factorDl;
		} else if (CLOUD_VIA_RADIO && sourceDeviceId == SimSettings.CLOUD_DATACENTER_ID) {
			RadioLink l = getCurrentLink(destDeviceId);
			if (l.outage || l.factorDl <= 0) return 0;
		}
		return delay;
	}
}
