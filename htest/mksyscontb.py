"""Syscon behavioral testbench: finisher poweroff/reboot/fail codes, scratchpad, and IDs."""
import pathlib
import sys

out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
out.mkdir(parents=True, exist_ok=True)

(out / "SysconTb.bsv").write_text('''package SysconTb;

import RegIf::*;
import Syscon::*;

(* synthesize *)
module mkSysconTb(Empty);
  SysconIfc#(8, 32) dut <- mkSyscon(SysconCfg { reserved: 0 });
  Reg#(Bit#(8)) step <- mkReg(0);
  Reg#(Bool) bad <- mkReg(False);

  rule run;
    case (step)
      0: noAction; // let drive_id latch arch_id_r
      1: begin
        let rsp <- dut.regs.access(RegReq { addr: 8'hF4, write: False, wdata: 0, wstrb: 4'hF });
        if (rsp.rdata != 32'h0600_0041) begin $display("FAIL arch_id=%08h", rsp.rdata); bad <= True; end
        let _ <- dut.regs.access(RegReq { addr: 8'h10, write: True, wdata: 32'hCAFE_BABE, wstrb: 4'hF });
      end
      2: begin
        let rsp <- dut.regs.access(RegReq { addr: 8'h10, write: False, wdata: 0, wstrb: 4'hF });
        if (rsp.rdata != 32'hCAFE_BABE) begin $display("FAIL scratch0=%08h", rsp.rdata); bad <= True; end
        let _ <- dut.regs.access(RegReq { addr: 8'h00, write: True, wdata: 32'h002A_3333, wstrb: 4'hF });
      end
      4: begin
        if (!dut.fail || dut.exitCode != 16'h002A || dut.poweroff || dut.reboot) begin
          $display("FAIL code fail=%b code=%0d", dut.fail, dut.exitCode);
          bad <= True;
        end
        let _ <- dut.regs.access(RegReq { addr: 8'h00, write: True, wdata: 32'h0000_7777, wstrb: 4'hF });
      end
      6: begin
        if (!dut.reboot || dut.fail || dut.poweroff) begin
          $display("FAIL reboot=%b", dut.reboot);
          bad <= True;
        end
        let _ <- dut.regs.access(RegReq { addr: 8'h00, write: True, wdata: 32'h0000_5555, wstrb: 4'hF });
      end
      9: begin
        let rsp <- dut.regs.access(RegReq { addr: 8'h04, write: False, wdata: 0, wstrb: 4'hF });
        if (!dut.poweroff || dut.reboot || dut.fail || rsp.rdata != 32'h0000_5555) begin
          $display("FAIL poweroff=%b cause=%08h", dut.poweroff, rsp.rdata);
          bad <= True;
        end
      end
      default: if (step >= 10) begin
        if (bad) $finish(1);
        else begin $display("PASS SysconTb"); $finish(0); end
      end
    endcase
    step <= step + 1;
  endrule
endmodule

endpackage
''', encoding="utf-8")
