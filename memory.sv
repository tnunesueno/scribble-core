// Two asynchronous reads for the teaching core. Large designs need synchronous RAM.
module memory(input logic clk, input logic [15:0] pc,addr,
              input logic [31:0] data, input logic [3:0] mask,
              output logic [31:0] ins,q);
    logic [31:0] ram [0:16383];
    initial $readmemh("firmware.hex",ram);
    assign ins = ram[pc[15:2]];
    assign q = ram[addr[15:2]];
    always @(posedge clk)
        for (integer k=0;k<4;k++)
            if (mask[k]) ram[addr[15:2]][8*k +: 8] <= data[8*k +: 8];
endmodule
