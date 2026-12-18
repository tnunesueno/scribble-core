module isa(input logic [31:0] ins, output logic [31:0] imm);
    always_comb case (ins[6:0])
        7'h37,7'h17: imm = {ins[31:12],12'b0};
        7'h23: imm = {{20{ins[31]}},ins[31:25],ins[11:7]};
        7'h63: imm = {{19{ins[31]}},ins[31],ins[7],ins[30:25],ins[11:8],1'b0};
        7'h6f: imm = {{11{ins[31]}},ins[31],ins[19:12],ins[20],ins[30:21],1'b0};
        default: imm = {{20{ins[31]}},ins[31:20]};
    endcase
endmodule
