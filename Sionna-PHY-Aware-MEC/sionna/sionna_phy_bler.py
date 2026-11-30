"""
Sionna PHY link-level validation: 5G NR PUSCH (LDPC, LS channel estimation,
LMMSE detection) over AWGN for several MCS indices -> transport-block BLER vs SNR.
Compared with the Sionna SYS PHY-abstraction BLER tables that the MEC rate
table is built from.
"""
import os, json, numpy as np, torch
from sionna.phy.nr import PUSCHConfig, PUSCHTransmitter, PUSCHReceiver
from sionna.phy.channel import AWGN
import sionna.sys as sy

OUT = os.environ.get("OUT", "out")
torch.manual_seed(1)
MCS_LIST = [5, 15, 25] if os.environ.get("QUICK") else [5, 10, 15, 20, 25]
BATCH, MAX_ITER, MIN_ERR = 32, 8, 50

res = {}
phy_abs = sy.PHYAbstraction()
for mcs in MCS_LIST:
    cfg = PUSCHConfig()
    cfg.carrier.subcarrier_spacing = 30
    cfg.carrier.n_size_grid = 24            # 24 PRBs keeps CPU run-time small
    cfg.tb.mcs_index = mcs
    cfg.tb.mcs_table = 1
    cfg.dmrs.additional_position = 1
    tx = PUSCHTransmitter(cfg)
    rx = PUSCHReceiver(tx)
    ch = AWGN()
    # SNR grid around the waterfall of this MCS
    qm_r = float(cfg.tb.num_bits_per_symbol * cfg.tb.target_coderate)
    snr_c = 10*np.log10(2**qm_r - 1)
    snrs = np.round(np.arange(snr_c + 0.5, snr_c + 7.01, 0.5), 2)
    blers = []
    for snr in snrs:
        no = 10**(-snr/10)
        err = tot = 0
        for _ in range(MAX_ITER):
            x, b = tx(BATCH)
            y = ch(x, no)
            b_hat = rx(y, no)
            tb_err = (b != b_hat).any(dim=-1).float()
            err += int(tb_err.sum()); tot += tb_err.numel()
            if err >= MIN_ERR:
                break
        blers.append(err/tot)
        print(f"MCS {mcs:2d} SNR {snr:5.1f} dB BLER {err/tot:.3f}", flush=True)
        if err == 0:
            break
    # PHY abstraction curve for the same MCS (PUSCH, table 1)
    grid = torch.linspace(float(snrs[0]), float(snrs[-1]), 60)
    ab = phy_abs.get_bler(mcs_index=torch.full_like(grid, mcs, dtype=torch.int32), mcs_table_index=1,
                          mcs_category=0, cb_size=int(cfg.tb_size) if hasattr(cfg, "tb_size") else 4000,
                          snr_eff=10**(grid/10))
    res[mcs] = dict(snr=snrs[:len(blers)].tolist(), bler=blers, qm=int(cfg.tb.num_bits_per_symbol.item() if hasattr(cfg.tb.num_bits_per_symbol,"item") else cfg.tb.num_bits_per_symbol),
                    rate=float(cfg.tb.target_coderate.item() if hasattr(cfg.tb.target_coderate,"item") else cfg.tb.target_coderate), abs_snr=grid.tolist(), abs_bler=ab.tolist(),
                    tb_size=int(cfg.tb_size))
with open(f"{OUT}/pusch_bler.json", "w") as f:
    json.dump(res, f)
