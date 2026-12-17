module accelerator(input logic [31:0] a,b, output logic signed [31:0] dot);
    wire signed [15:0] product [0:3];
    for (genvar k=0; k<4; k++) begin : lane
        assign product[k] = $signed(a[k*8 +: 8]) * $signed(b[k*8 +: 8]);
    end
    assign dot = product[0]+product[1]+product[2]+product[3];
endmodule
