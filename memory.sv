// Dual-port block RAM: one port fetches instructions, the other loads and stores.
// Both reads are clocked, so data appears one clock after its address.
module memory(input logic clk, input logic [17:0] fetch,addr,
              input logic [31:0] data, input logic [3:0] mask,
              output logic [31:0] ins,q);
    logic [31:0] ram [0:49151];
    initial $readmemh("firmware.hex",ram);
    always @(posedge clk) ins <= ram[fetch[17:2]];
    always @(posedge clk) begin
        q <= ram[addr[17:2]];
        for (integer k=0;k<4;k++)
            if (mask[k]) ram[addr[17:2]][8*k +: 8] <= data[8*k +: 8];
    end
endmodule
