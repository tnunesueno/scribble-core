// Multiplies one input vector by a matrix of signed bytes, LANES products per
// clock. The CPU fills the vector, sets base/length/rows, writes START, polls
// START until it reads 0, then reads one raw 32-bit sum per row.
// Bias, rounding and pooling stay in software.
//
//   0x40000-0x407ff  input vector (write only)
//   0x40800  START   write to begin, reads 1 while busy
//   0x40804  BASE    first weight word (one word = LANES bytes)
//   0x40808  LENGTH  words per row
//   0x4080c  ROWS    number of rows, 1-512
//   0x41000-0x417ff  results, one 32-bit sum per row (read only)
module mac_engine #(parameter integer LANES=16)(   // 4, 8, 16 or 32
    input logic clk,reset,store, input logic [15:0] addr,
    input logic [31:0] data, input logic [3:0] mask, output logic [31:0] q);
    localparam integer BANKS=LANES/4;              // 32-bit slices of the vector
    localparam integer WORDS=163840/LANES;         // 160 KiB of weights
    localparam integer DEPTH=2048/LANES;           // 2 KiB of inputs

    logic [LANES*8-1:0] weights [0:WORDS-1];
    logic [31:0] results [0:511];
    initial $readmemh("weights.hex",weights);

    logic [31:0] base,length,rows,waddr,word,row;
    logic running,v1,v2,v3,last1,last2,last3;
    logic [8:0] row1,row2,row3;
    wire control=store && addr[15:11]==5'b00001;   // 0x0800-0x0fff
    wire busy=running || v1 || v2 || v3;
    wire last=word==length-1;
    assign q=addr[12] ? results[addr[10:2]] : {31'b0,busy};

    // Sequencer: walk through every word of every row without pausing.
    always_ff @(posedge clk) begin
        if(reset) running<=0;
        else if(running) begin
            waddr<=waddr+1;
            word<=last ? 0 : word+1;
            if(last) begin
                row<=row+1;
                if(row==rows-1) running<=0;
            end
        end else if(control && !busy) case(addr[3:2])
            0: begin running<=1; waddr<=base; word<=0; row<=0; end
            1: base<=data;
            2: length<=data;
            3: rows<=data;
        endcase
    end

    // Stage 1: clocked memory reads, so both memories can become block RAM.
    logic [LANES*8-1:0] w;
    wire [LANES*8-1:0] x;
    always_ff @(posedge clk) w<=weights[waddr];
    for (genvar g=0; g<BANKS; g++) begin : bank
        logic [31:0] ram [0:DEPTH-1];
        logic [31:0] out;
        // Padding bytes are read before anything writes them, so start at zero.
        initial for (integer i=0;i<DEPTH;i++) ram[i]=0;
        wire hit=store && addr[15:11]==0 && (addr[10:2]%BANKS)==g;
        always_ff @(posedge clk) begin
            for (integer k=0;k<4;k++)
                if(hit && mask[k]) ram[addr[10:2]/BANKS][8*k +: 8]<=data[8*k +: 8];
            out<=ram[word];
        end
        assign x[g*32 +: 32]=out;
    end

    // Stage 2: one multiplier per lane.
    logic signed [15:0] product [0:LANES-1];
    for (genvar k=0; k<LANES; k++) begin : lane
        always_ff @(posedge clk)
            product[k]<=$signed(w[k*8 +: 8])*$signed(x[k*8 +: 8]);
    end

    // Stage 3 adds the lanes. Stage 4 accumulates words into a row.
    logic signed [31:0] sum,acc;
    always_ff @(posedge clk) begin : add
        logic signed [31:0] total;
        total=0;
        for (integer k=0;k<LANES;k++) total=total+product[k];
        sum<=total;
        if(reset) begin v1<=0; v2<=0; v3<=0; acc<=0; end
        else begin
            v1<=running; v2<=v1; v3<=v2;
            if(v3) acc<=last3 ? 0 : acc+sum;
        end
        last1<=last; last2<=last1; last3<=last2;
        row1<=row[8:0]; row2<=row1; row3<=row2;
        if(v3 && last3) results[row3]<=acc+sum;
    end
endmodule
