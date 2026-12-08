"""Syscon behavioral testbench: finisher poweroff/reboot/fail codes, scratchpad, IDs, and optional pvpanic."""
import json
import pathlib
import sys

out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
out.mkdir(parents=True, exist_ok=True)
cfg = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
label = cfg.get("label", "")
k = cfg.get("knobs") or {}
pv = bool(k.get("pvpanic", False))

(out / f"Syscon{label}Tb.bsv").write_text(f'''package Syscon{label}Tb;

import ConfigReg::*;
import RegIf::*;
import Syscon::*;

(* synthesize *)
module mkSyscon{label}Tb(Empty);
  SysconIfc#(8, 32) dut <- mkSyscon(SysconCfg {{ pvpanic: {str(pv).title()} }});
  Reg#(Bit#(8)) step <- mkConfigReg(0);
  Reg#(Bool) bad <- mkReg(False);

  rule run;
    Bool failNow = False;
    case (step)
      0: noAction;
      1: begin
        let rsp <- dut.regs.access(RegReq {{ addr: 8'hF4, write: False, wdata: 0, wstrb: 4'hF }});
        if (rsp.rdata != 32'h0600_0041) begin $display("FAIL arch_id=%08h", rsp.rdata); failNow = True; end
      end
      2: begin
        let _ <- dut.regs.access(RegReq {{ addr: 8'h10, write: True, wdata: 32'hCAFE_BABE, wstrb: 4'hF }});
      end
      3: begin
        let rsp <- dut.regs.access(RegReq {{ addr: 8'h10, write: False, wdata: 0, wstrb: 4'hF }});
        if (rsp.rdata != 32'hCAFE_BABE) begin $display("FAIL scratch0=%08h", rsp.rdata); failNow = True; end
      end
      4: begin
        if ({str(pv).title()}) begin
          let _ <- dut.regs.access(RegReq {{ addr: 8'h24, write: True, wdata: 32'h1, wstrb: 4'hF }});
        end
      end
      5: begin
        if ({str(pv).title()}) begin
          let rcap <- dut.regs.access(RegReq {{ addr: 8'h20, write: False, wdata: 0, wstrb: 4'hF }});
          if (rcap.rdata != 32'h3) begin $display("FAIL pvpanic_cap=%08h", rcap.rdata); failNow = True; end
        end
      end
      6: begin
        if ({str(pv).title()} && !dut.panicked) begin $display("FAIL pvpanic"); failNow = True; end
        let _ <- dut.regs.access(RegReq {{ addr: 8'h00, write: True, wdata: 32'h002A_3333, wstrb: 4'hF }});
      end
      7: begin
        if ({str(pv).title()}) begin
          let rsts <- dut.regs.access(RegReq {{ addr: 8'h28, write: False, wdata: 0, wstrb: 4'hF }});
          if (rsts.rdata != 32'h1) begin $display("FAIL pvpanic_sts=%08h", rsts.rdata); failNow = True; end
        end
      end
      8: begin
        if (!dut.fail || dut.exitCode != 16'h002A || dut.poweroff || dut.reboot) begin
          $display("FAIL code fail=%b code=%0d", dut.fail, dut.exitCode);
          failNow = True;
        end
      end
      9: begin
        let _ <- dut.regs.access(RegReq {{ addr: 8'h00, write: True, wdata: 32'h0000_7777, wstrb: 4'hF }});
      end
      11: begin
        if (!dut.reboot || dut.fail || dut.poweroff) begin
          $display("FAIL reboot=%b", dut.reboot);
          failNow = True;
        end
      end
      12: begin
        let _ <- dut.regs.access(RegReq {{ addr: 8'h00, write: True, wdata: 32'h0000_5555, wstrb: 4'hF }});
      end
      14: begin
        let rsp <- dut.regs.access(RegReq {{ addr: 8'h04, write: False, wdata: 0, wstrb: 4'hF }});
        if (!dut.poweroff || dut.reboot || dut.fail || rsp.rdata != 32'h0000_5555) begin
          $display("FAIL poweroff=%b cause=%08h", dut.poweroff, rsp.rdata);
          failNow = True;
        end
      end
      default: if (step >= 16) begin
        if (bad || failNow) $finish(1);
        else begin $display("PASS SysconTb"); $finish(0); end
      end
    endcase
    if (failNow) bad <= True;
    step <= step + 1;
  endrule
endmodule

endpackage
''', encoding="utf-8")
