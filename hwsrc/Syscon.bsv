package Syscon;

import ConfigReg::*;
import RegIf::*;
import SysconRegs::*;

typedef struct {
  Bool pvpanic;
} SysconCfg;

interface SysconIfc#(numeric type aw, numeric type dw);
  interface RegIf#(aw, dw) regs;
  (* always_ready *) method Bool poweroff;
  (* always_ready *) method Bool reboot;
  (* always_ready *) method Bool fail;
  (* always_ready *) method Bool panicked;
  (* always_ready *) method Bit#(16) exitCode;
endinterface

module mkSyscon#(SysconCfg cfg)(SysconIfc#(aw, dw))
    provisos (Mul#(TDiv#(dw, 8), 8, dw), Add#(_a, 8, aw), Add#(_w0, 32, dw));

  SysconRegsIfc#(aw, dw) r <- mkSysconRegs(SysconRegsCfg { pvpanic: cfg.pvpanic });

  Reg#(Bool)      pwrOffR <- mkReg(False);
  Reg#(Bool)      rebootR <- mkReg(False);
  Reg#(Bool)      failR   <- mkReg(False);
  Reg#(Bit#(16))  codeR   <- mkReg(0);
  Reg#(Bit#(32))  causeR  <- mkReg(0);
  Reg#(Bit#(32))  panicR  <- mkConfigReg(0);

  Wire#(Bool)     wrFinW  <- mkDWire(False);
  Wire#(Bit#(32)) wrValW  <- mkDWire(0);

  (* no_implicit_conditions, fire_when_enabled *)
  rule drive_vol;
    r.pvpanic_cap_in(cfg.pvpanic ? 32'h3 : 0);
    r.pvpanic_sts_in(cfg.pvpanic ? panicR : 0);
  endrule

  rule drive_id;
    r.arch_id_in(32'h0600_0041);
    r.cap_in(cfg.pvpanic ? 32'h0000_000F : 32'h0000_0007);
    r.version_in(32'h0001_0000);
    r.rst_cause_in(causeR);
  endrule

  rule handle_finisher;
    if (wrFinW) begin
      Bit#(16) cmd = wrValW[15:0];
      Bit#(16) code = wrValW[31:16];
      if (cmd == 16'h5555) begin
        pwrOffR <= True;
        rebootR <= False;
        failR   <= False;
        codeR   <= 0;
        causeR  <= wrValW;
      end else if (cmd == 16'h7777) begin
        pwrOffR <= False;
        rebootR <= True;
        failR   <= False;
        codeR   <= 0;
        causeR  <= wrValW;
      end else if (cmd == 16'h3333) begin
        pwrOffR <= False;
        rebootR <= False;
        failR   <= True;
        codeR   <= code;
        causeR  <= wrValW;
      end
    end
    if (cfg.pvpanic && r.pvpanic_evt_wr) begin
      panicR <= panicR | (r.pvpanic_evt_wr_val & 32'h3);
    end
  endrule

  interface RegIf regs;
    method ActionValue#(RegRsp#(dw)) access(RegReq#(aw, dw) req);
      if (req.write && truncate(req.addr) == 8'h00) begin
        wrFinW <= True;
        wrValW <= truncate(req.wdata);
      end
      let rsp <- r.regs.access(req);
      return rsp;
    endmethod
  endinterface

  method Bool poweroff = pwrOffR;
  method Bool reboot   = rebootR;
  method Bool fail     = failR;
  method Bool panicked = cfg.pvpanic && (panicR[0] == 1'b1);
  method Bit#(16) exitCode = codeR;
endmodule

endpackage
