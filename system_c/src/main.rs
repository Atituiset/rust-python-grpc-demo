mod generated;

use generated::{Empty, DataResponse, DataServiceClient};
use tonic::Response;

async fn fetch_data_from_b() -> Result<DataResponse, Box<dyn std::error::Error + Send + Sync>> {
    let mut client: DataServiceClient = DataServiceClient::connect("http://[::1]:5003").await?;
    let response: Response<DataResponse> = client.get_data().await?;
    Ok(response.into_inner())
}

async fn display_data(data: &DataResponse) {
    println!("=== Data from System B (via gRPC) ===");
    println!("Timestamp: {}", data.timestamp);
    println!("Items:");
    for item in &data.items {
        println!("  - id: {}, name: {}, value: {}", item.id, item.name, item.value);
    }
}

#[tokio::main]
async fn main() {
    println!("System C starting - connecting to System B at [::1]:5003");

    loop {
        match fetch_data_from_b().await {
            Ok(data) => {
                display_data(&data).await;
            }
            Err(e) => {
                eprintln!("Error fetching data: {}", e);
            }
        }
        println!("\nNext fetch in 10 seconds...\n");
        tokio::time::sleep(tokio::time::Duration::from_secs(10)).await;
    }
}
