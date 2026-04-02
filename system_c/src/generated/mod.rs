pub mod data {
    tonic::include_proto!("data");
}

pub use data::{DataResponse, Empty};
#[allow(unused_imports)]
pub use data::DataItem; // re-export for potential external use
pub use data::data_service_client::DataServiceClient;
